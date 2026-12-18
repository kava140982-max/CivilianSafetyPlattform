module JuliaTraceAdapter
using JSON3
include(joinpath(@__DIR__, "..", "platform.jl"))
const CSP = CivilianSafetyPlatform
const T = CSP.SafeTypes
const P = CSP.SafePhysics
const C = CSP.SafeComms
const A = CSP.SafeAlgorithms
const G = CSP.SafetyGates

const TRACE_SCHEMA = "civilian-safety-trace/1.0"

function obj(x, field)
    x isa AbstractDict || x isa JSON3.Object || throw(ArgumentError("$field must be an object"))
    x
end
function finite(x, field)
    x isa Bool && throw(ArgumentError("$field must be a finite number"))
    x isa Real && isfinite(x) || throw(ArgumentError("$field must be a finite number"))
    Float64(x)
end
function vec(x, field)
    obj(x, field)
    all(k -> haskey(x, k), ("x", "y", "z")) || throw(ArgumentError("$field must contain x, y and z"))
    T.Vec3(finite(x["x"], "$field.x"), finite(x["y"], "$field.y"), finite(x["z"], "$field.z"))
end
function validate_scenario(s)
    obj(s, "scenario")
    required = ("scenario_id", "seed", "initial_state", "communication", "time", "failure_events", "expected_safety_rules")
    all(k -> haskey(s, k), required) || throw(ArgumentError("scenario missing required fields"))
    s["scenario_id"] isa AbstractString && !isempty(s["scenario_id"]) || throw(ArgumentError("scenario_id must be a non-empty string"))
    s["seed"] isa Integer && !(s["seed"] isa Bool) || throw(ArgumentError("seed must be an integer"))
    init = obj(s["initial_state"], "initial_state")
    ids = Int[]
    agents = get(init, "agents", nothing)
    agents isa AbstractVector && !isempty(agents) || throw(ArgumentError("initial_state.agents must be a non-empty array"))
    for (i, item) in enumerate(agents)
        a = obj(item, "agents[$i]")
        haskey(a, "agent_id") && haskey(a, "position") && haskey(a, "velocity") && haskey(a, "status") || throw(ArgumentError("agents[$i] missing required fields"))
        id = a["agent_id"]
        id isa Integer && !(id isa Bool) && id > 0 || throw(ArgumentError("agent_id must be a positive integer"))
        push!(ids, Int(id)); vec(a["position"], "agents[$i].position"); vec(a["velocity"], "agents[$i].velocity")
        a["status"] in ("active", "failed", "emergency_brake") || throw(ArgumentError("unsupported agent status"))
    end
    ids == sort(unique(ids)) || throw(ArgumentError("agents must have unique ascending agent_id values"))
    haskey(init, "object") && haskey(init, "crowd_zones") && haskey(init, "no_fly_zones") || throw(ArgumentError("initial_state missing object or zones"))
    o = obj(init["object"], "object")
    all(k -> haskey(o, k), ("position", "velocity", "radius", "monitored")) || throw(ArgumentError("object missing required fields"))
    for k in ("position", "velocity"); vec(o[k], "object.$k"); end
    finite(o["radius"], "object.radius") > 0 && o["monitored"] isa Bool || throw(ArgumentError("object radius/monitored invalid"))
    for key in ("crowd_zones", "no_fly_zones")
        zones = init[key]; zones isa AbstractVector && !isempty(zones) || throw(ArgumentError("$key must be a non-empty array"))
        for z in zones
            item = obj(z, key); all(k -> haskey(item,k), ("center","radius")) || throw(ArgumentError("$key zone missing required fields"))
            vec(item["center"], "$key.center"); finite(item["radius"], "$key.radius") > 0 || throw(ArgumentError("zone radius must be positive"))
            if key == "crowd_zones"
                d = finite(get(item, "density", 1.0), "density"); 0 <= d <= 1 || throw(ArgumentError("crowd density must be within [0,1]"))
            else
                finite(get(item, "altitude_min", 0.0), "altitude_min") <= finite(get(item, "altitude_max", 0.0), "altitude_max") || throw(ArgumentError("invalid altitude bounds"))
            end
        end
    end
    comm = obj(s["communication"], "communication")
    loss=finite(comm["packet_loss"], "packet_loss"); lmin=finite(comm["latency_min_s"], "latency_min_s"); lmax=finite(comm["latency_max_s"], "latency_max_s"); range=finite(comm["communication_range_m"], "communication_range_m")
    0 <= loss < 1 && 0 <= lmin <= lmax && range > 0 || throw(ArgumentError("communication bounds are invalid"))
    tm=obj(s["time"], "time"); start=finite(tm["start_s"], "start_s"); dt=finite(tm["dt_s"], "dt_s"); horizon=finite(tm["horizon_s"], "horizon_s")
    start >= 0 && dt > 0 && horizon > start || throw(ArgumentError("time bounds are invalid"))
    events=s["failure_events"]; events isa AbstractVector || throw(ArgumentError("failure_events must be an array")); previous=start
    for e in events
        event=obj(e, "failure event"); all(k -> haskey(event,k), ("time_s","agent_id","kind")) || throw(ArgumentError("failure event missing required fields"))
        t=finite(event["time_s"], "event time"); t >= previous && t <= horizon || throw(ArgumentError("failure events must be ordered and within time range"))
        id=event["agent_id"]; id isa Integer && !(id isa Bool) && id in ids && event["kind"] == "agent_failure" || throw(ArgumentError("invalid failure event")); previous=t
    end
    rules=s["expected_safety_rules"]; rules isa AbstractVector && !isempty(rules) || throw(ArgumentError("expected_safety_rules must be non-empty"))
    for rule in rules
        r=obj(rule, "safety rule"); all(k -> haskey(r,k), ("rule_id","description","severity")) || throw(ArgumentError("safety rule missing fields"))
        r["rule_id"] isa AbstractString && !isempty(r["rule_id"]) && r["description"] isa AbstractString && !isempty(r["description"]) || throw(ArgumentError("safety rule id and description must be non-empty strings"))
        r["severity"] in ("low","medium","high","critical") || throw(ArgumentError("invalid rule severity"))
    end
    true
end

function run_trace(scenario)
    validate_scenario(scenario)
    init=scenario["initial_state"]; tm=scenario["time"]; comm=scenario["communication"]
    v(x)=vec(x, "vector")
    states=Dict("active"=>T.ACTIVE, "failed"=>T.FAILED, "emergency_brake"=>T.EMERGENCY_BRAKE)
    agents=T.Agent[T.Agent(Int(a["agent_id"]),v(a["position"]),v(a["velocity"]),states[String(a["status"])],T.Vec3(0,0,0),nothing) for a in init["agents"]]
    o=init["object"]; crowd0=init["crowd_zones"][1]
    crowd=T.CrowdZone(v(crowd0["center"]),Float64(crowd0["radius"]),Float64(get(crowd0,"density",1.0)))
    nofly=T.NoFlyZone[T.NoFlyZone(v(z["center"]),Float64(z["radius"]),Float64(get(z,"altitude_min",0.0)),Float64(get(z,"altitude_max",0.0))) for z in init["no_fly_zones"]]
    world=T.World(Float64(tm["start_s"]),Float64(tm["dt_s"]),agents,T.AerialObject(v(o["position"]),v(o["velocity"]),Float64(o["radius"]),Bool(o["monitored"])),crowd,nofly,T.SafeZone[],0,0.0)
    model=C.CommsModel(Float64(comm["packet_loss"]),Float64(comm["latency_min_s"]),Float64(comm["latency_max_s"]),Int(scenario["seed"]); deterministic_trace=true)
    horizon=Float64(tm["horizon_s"]); params=get(scenario,"parameters",Dict())
    minsep=Float64(get(params,"minimum_agent_separation_m",18.0)); safe=Float64(get(params,"safe_distance_m",35.0))
    events=scenario["failure_events"]; ei=1; steps=Any[]; sent_total=0; delivered_total=0; dropped_total=0; blocks=0; brakes=0; n=0
    while world.time < horizon - 1e-9
        C.set_round!(model,n)
        while ei <= length(events) && Float64(events[ei]["time_s"]) <= world.time + 1e-9
            e=events[ei]; a=only(filter(x->x.id==Int(e["agent_id"]),world.agents)); a.status=T.FAILED; a.failure_time=world.time; ei+=1
        end
        active=[a for a in world.agents if a.status != T.FAILED]
        attempted=length(active)*max(length(active)-1,0); beforeq=length(model.queue)
        for a in active; C.enqueue!(model,world,a.id,:observation,world.object.position); end
        enqueued=length(model.queue)-beforeq; dropped_total+=attempted-enqueued; sent_total+=attempted
        delivered=C.deliver!(model,world); delivered_total+=length(delivered); A.average_consensus!(world,delivered)
        goals=A.observation_goals(world,safe); allowed,_=A.safety_gate(world,goals,minsep); stepblocks=0
        if !allowed; stepblocks+=1; goals=Dict(a.id=>a.position for a in active); end
        before=Dict(a.id=>a.status for a in world.agents); P.step_agents!(world,goals); P.step_object!(world.object,world.dt)
        state,risk=G.evaluate_safety(world,minsep); state==:blocked && (stepblocks+=1)
        stepbrakes=count(a->before[a.id] != T.EMERGENCY_BRAKE && a.status==T.EMERGENCY_BRAKE,world.agents)
        blocks+=stepblocks; brakes+=stepbrakes
        activeids=sort([a.id for a in world.agents if a.status != T.FAILED]); failedids=sort([a.id for a in world.agents if a.status==T.FAILED])
        coord=min(1.0,sum(T.distance(a.position,get(goals,a.id,a.position)) for a in world.agents if a.status != T.FAILED)/max(1,length(activeids))/50.0)
        push!(steps,Dict("step"=>n,"time_s"=>world.time,"status"=>"RUNNING","active_agents"=>activeids,"failed_agents"=>failedids,
            "safety_blocks"=>blocks,"emergency_brakes"=>brakes,"candidate_count"=>length(goals),"solver_status"=>"NOT_APPLICABLE",
            "risk_values"=>Dict("civilian_risk"=>risk,"coordination_risk"=>coord,"aggregate_risk"=>max(risk,coord)),
            "communication_counters"=>Dict("sent"=>sent_total,"delivered"=>delivered_total,"dropped"=>dropped_total,"pending"=>length(model.queue))))
        world.time+=world.dt; n+=1
    end
    !isempty(steps) && (steps[end]["status"]=steps[end]["risk_values"]["aggregate_risk"] <= 0.25 ? "PASS" : "REVIEW")
    trace=Dict("schema"=>TRACE_SCHEMA,"scenario_id"=>String(scenario["scenario_id"]),"seed"=>Int(scenario["seed"]),"engine"=>"julia","steps"=>steps)
    normalize(trace)
end
function normalize(trace)
    length(trace["steps"]) > 0 || throw(ArgumentError("trace must have steps"))
    for (i,st) in enumerate(trace["steps"])
        st["step"]==i-1 || throw(ArgumentError("trace step indexes must be contiguous"))
        for (k,v) in st["risk_values"]; isfinite(v) && 0 <= v <= 1 || throw(ArgumentError("risk out of range: $k")); st["risk_values"][k]=round(Float64(v),digits=6); end
        st["time_s"]=round(Float64(st["time_s"]),digits=6)
    end
    trace
end
function canonical_json(x)
    x isa AbstractDict && return "{" * join((JSON3.write(String(k))*":"*canonical_json(x[k]) for k in sort!(collect(keys(x)); by=string)), ",") * "}"
    x isa AbstractVector && return "[" * join(canonical_json.(x), ",") * "]"
    JSON3.write(x)
end
function write_trace(trace,path)
    open(path,"w") do io; write(io,canonical_json(trace),"\n"); end
end
function main(args=ARGS)
    length(args)==2 || error("usage: julia --project=. scripts/julia_trace.jl SCENARIO.json OUTPUT.json")
    scenario=JSON3.read(read(args[1],String)); trace=run_trace(scenario); write_trace(trace,args[2])
    println(JSON3.write(Dict("schema"=>trace["schema"],"steps"=>length(trace["steps"]),"output"=>args[2])))
    0
end
end

if abspath(PROGRAM_FILE)==@__FILE__
    exit(JuliaTraceAdapter.main())
end
