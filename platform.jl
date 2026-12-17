module CivilianSafetyPlatform
using Random
using Statistics
using SHA
using JSON3

include("types.jl")
include("physics.jl")
include("comms.jl")
include("algorithms.jl")
include("safety.jl")
using .SafeTypes, .SafePhysics, .SafeComms, .SafeAlgorithms, .SafetyGates

export PlatformConfig, Scenario, Strategy, AverageStrategy, WeightedStrategy, DistributedStrategy,
       load_config, scenario_catalog, run_simulation, run_benchmark_suite, write_json_report,
       mean_stats, safe_step!, parse_bool

mutable struct PlatformConfig
    scenario::String
    agents::Int
    object_speed::Float64
    crowd_radius::Float64
    minimum_separation::Float64
    packet_loss::Float64
    latency_min::Float64
    latency_max::Float64
    communication_range::Float64
    duration::Float64
    dt::Float64
    seed::Int
    runs::Int
    failure_times::Vector{Float64}
    conflicting_observations::Bool
    dynamic_crowd::Bool
    partitions::Bool
    high_latency::Bool
    observation_range::Float64
    safe_distance::Float64
end

function PlatformConfig(;scenario="normal", agents=5, object_speed=50.0, crowd_radius=90.0,
    minimum_separation=18.0, packet_loss=0.2, latency_min=0.01, latency_max=0.2,
    communication_range=250.0, duration=20.0, dt=0.1, seed=7, runs=1,
    failure_times=Float64[8.0], conflicting_observations=false, dynamic_crowd=false,
    partitions=false, high_latency=false, observation_range=300.0, safe_distance=35.0)
    PlatformConfig(String(scenario),Int(agents),Float64(object_speed),Float64(crowd_radius),
      Float64(minimum_separation),Float64(packet_loss),Float64(latency_min),Float64(latency_max),
      Float64(communication_range),Float64(duration),Float64(dt),Int(seed),Int(runs),
      Float64.(failure_times),Bool(conflicting_observations),Bool(dynamic_crowd),Bool(partitions),
      Bool(high_latency),Float64(observation_range),Float64(safe_distance))
end

parse_bool(s) = lowercase(strip(s)) in ("true","1","yes")
function load_config(path::AbstractString)
    data = try
        JSON3.read(read(path, String))
    catch err
        throw(ArgumentError("invalid JSON configuration: $(sprint(showerror, err))"))
    end
    data isa JSON3.Object || throw(ArgumentError("configuration root must be a JSON object"))
    required = ("scenario", "agents", "object_speed_mps", "crowd_radius_m",
      "minimum_agent_separation_m", "packet_loss", "latency_min_s", "latency_max_s",
      "simulation_duration_s", "agent_failure_time_s", "seed", "runs", "safety_policy")
    missing = [key for key in required if !haskey(data, key)]
    isempty(missing) || throw(ArgumentError("missing required configuration fields: $(join(missing, ", "))"))
    policy = data["safety_policy"]
    policy isa JSON3.Object || throw(ArgumentError("safety_policy must be an object"))
    for key in ("no_physical_interception", "no_target_control", "no_weaponization", "crowd_protection_priority")
        haskey(policy, key) && policy[key] === true || throw(ArgumentError("safety policy flag $(key) must be true"))
    end
    as_float(key) = try Float64(data[key]) catch; throw(ArgumentError("$(key) must be numeric")) end
    as_int(key) = try Int(data[key]) catch; throw(ArgumentError("$(key) must be an integer")) end
    cfg = PlatformConfig(scenario=String(data["scenario"]), agents=as_int("agents"),
      object_speed=as_float("object_speed_mps"), crowd_radius=as_float("crowd_radius_m"),
      minimum_separation=as_float("minimum_agent_separation_m"), packet_loss=as_float("packet_loss"),
      latency_min=as_float("latency_min_s"), latency_max=as_float("latency_max_s"),
      duration=as_float("simulation_duration_s"), failure_times=Float64[as_float("agent_failure_time_s")],
      seed=as_int("seed"), runs=as_int("runs"),
      dynamic_crowd=haskey(data,"dynamic_crowd") ? Bool(data["dynamic_crowd"]) : false,
      conflicting_observations=haskey(data,"conflicting_observations") ? Bool(data["conflicting_observations"]) : false,
      partitions=haskey(data,"partitions") ? Bool(data["partitions"]) : false,
      high_latency=haskey(data,"high_latency") ? Bool(data["high_latency"]) : false)
    validate_config(cfg)
    cfg
end

struct Scenario
    name::String
    failures::Vector{Int}
    packet_loss_multiplier::Float64
    latency_multiplier::Float64
    partition::Bool
    conflict::Bool
    moving_crowd::Bool
end
const SCENARIOS = [
 Scenario("normal",Int[],1.0,1.0,false,false,false),
 Scenario("single_agent_failure",[5],1.0,1.0,false,false,false),
 Scenario("multiple_agent_failure",[4,5],1.0,1.0,false,false,false),
 Scenario("high_packet_loss",Int[],4.0,1.0,false,false,false),
 Scenario("high_latency",Int[],1.0,8.0,false,false,false),
 Scenario("network_partition",Int[],1.0,1.0,true,false,false),
 Scenario("conflicting_observations",Int[],1.0,1.0,false,true,false),
 Scenario("dynamic_crowd",Int[],1.0,1.0,false,false,true),
 Scenario("multiple_objects",Int[],1.0,1.0,false,false,false),
 Scenario("combined_stress",[4,5],3.0,6.0,true,true,true),
 Scenario("coupled_network_failure_high_latency",Int[],2.5,12.0,true,true,false),
 Scenario("byzantine_agent",[5],1.5,1.0,false,true,false),
 Scenario("clock_skew",Int[],1.0,3.0,false,true,false),
 Scenario("message_reordering",Int[],2.0,4.0,false,false,false),
 Scenario("partial_observation",Int[],2.5,1.0,false,true,false),
 Scenario("sensor_dropout",[5],1.5,1.0,false,false,false),
 Scenario("stale_state",Int[],1.0,6.0,false,false,false)]
scenario_catalog() = SCENARIOS

function validate_config(cfg::PlatformConfig)
    cfg.agents > 0 || throw(ArgumentError("agents must be positive"))
    cfg.runs > 0 || throw(ArgumentError("runs must be positive"))
    isfinite(cfg.duration) && cfg.duration > 0 || throw(ArgumentError("duration must be finite and positive"))
    isfinite(cfg.dt) && cfg.dt > 0 || throw(ArgumentError("dt must be finite and positive"))
    all(isfinite, (cfg.object_speed, cfg.crowd_radius, cfg.minimum_separation,
      cfg.packet_loss, cfg.latency_min, cfg.latency_max, cfg.communication_range,
      cfg.observation_range, cfg.safe_distance)) ||
      throw(ArgumentError("numeric configuration values must be finite"))
    all(isfinite, cfg.failure_times) && all(0.0 <= t <= cfg.duration for t in cfg.failure_times) ||
      throw(ArgumentError("failure_times must be finite and within the simulation duration"))
    0 <= cfg.packet_loss < 1 || throw(ArgumentError("packet_loss must be in [0,1)"))
    0 <= cfg.latency_min <= cfg.latency_max || throw(ArgumentError("latency range is invalid"))
    cfg.object_speed >= 0 && cfg.crowd_radius > 0 && cfg.minimum_separation > 0 &&
      cfg.communication_range > 0 && cfg.observation_range > 0 && cfg.safe_distance > 0 ||
      throw(ArgumentError("physical configuration bounds are invalid"))
    any(s -> s.name == cfg.scenario, SCENARIOS) ||
      throw(ArgumentError("unknown scenario $(cfg.scenario)"))
    cfg
end

abstract type Strategy end
struct AverageStrategy <: Strategy end
struct WeightedStrategy <: Strategy end
struct DistributedStrategy <: Strategy end
strategy_name(::AverageStrategy)="average_consensus"
strategy_name(::WeightedStrategy)="weighted_consensus"
strategy_name(::DistributedStrategy)="distributed_consensus"

mutable struct EventLog
    time::Vector{Float64}; kind::Vector{String}; detail::Vector{String}
end
EventLog() = EventLog(Float64[],String[],String[])
log!(l,t,k,d)=(push!(l.time,t);push!(l.kind,k);push!(l.detail,d))

mutable struct RunResult
    strategy::String; scenario::String; seed::Int; mission_success::Bool; success_tier::String
    civilian_residual_risk::Float64; observation_coverage::Float64
    coordination_stability::Float64; reaction_time::Float64; time_to_safe_state::Float64
    communication_reliability::Float64; fault_tolerance::Float64; recovery_time::Float64
    safety_blocks::Int; emergency_brakes::Int; delivered::Int; sent::Int; events::EventLog
end

function scenario_for(cfg, name)
    idx=findfirst(s->s.name==name,SCENARIOS)
    idx === nothing && throw(ArgumentError("unknown scenario $(name)"))
    sc = SCENARIOS[idx]
    invalid = [id for id in sc.failures if id > cfg.agents]
    isempty(invalid) && return sc
    # Keep reduced-agent fuzz/benchmark runs executable while preserving the
    # failure role as the highest available agent. Never index outside w.agents.
    resolved = unique([min(id, cfg.agents) for id in sc.failures])
    Scenario(sc.name, resolved, sc.packet_loss_multiplier, sc.latency_multiplier,
      sc.partition, sc.conflict, sc.moving_crowd)
end
function build_world(cfg)
    initial_object=Vec3(-220.,0.,60.)
    agents=[Agent(i,Vec3(-80.0+30.0*i,-70.0,35.0),Vec3(0,0,0),SafeTypes.ACTIVE,initial_object,nothing) for i in 1:cfg.agents]
    World(0.0,cfg.dt,agents,AerialObject(initial_object,Vec3(cfg.object_speed,0.,0.),2.,false),
      CrowdZone(Vec3(0.,0.,0.),cfg.crowd_radius,1.),[NoFlyZone(Vec3(0.,0.,0.),cfg.crowd_radius+15,0.,120.)],
      [SafeZone(Vec3(-260.,160.,0.),50.),SafeZone(Vec3(260.,160.,0.),50.)],0,0.)
end

function robust_consensus!(w, delivered, ::AverageStrategy, log)
    average_consensus!(w,delivered)
end
function robust_consensus!(w, delivered, ::WeightedStrategy, log)
    for a in w.agents
        a.status==SafeTypes.FAILED && continue
        ms=filter(m->m.receiver==a.id,delivered)
        isempty(ms) && continue
        weights=[1/(1+max(0,w.time-m.sent_at)) for m in ms]; total=1+sum(weights)
        a.last_consensus=Vec3((a.last_consensus.x+sum(weights[i]*ms[i].payload.x for i in eachindex(ms)))/total,
          (a.last_consensus.y+sum(weights[i]*ms[i].payload.y for i in eachindex(ms)))/total,
          (a.last_consensus.z+sum(weights[i]*ms[i].payload.z for i in eachindex(ms)))/total)
    end
end
function robust_consensus!(w, delivered, ::DistributedStrategy, log)
    robust_consensus!(w,delivered,WeightedStrategy(),log)
    # bounded-information rule: only messages already delivered to that receiver are used
end

function safe_step!(w, goals, cfg, log)
    ok,reason=safety_gate(w,goals,cfg.minimum_separation)
    if !ok
        log!(log,w.time,"safety_block",string(reason)); w.warnings_issued+=1
        goals=Dict(a.id=>a.position for a in w.agents if a.status==SafeTypes.ACTIVE)
    end
    before=Dict(a.id=>a.status for a in w.agents)
    step_agents!(w,goals)
    for a in w.agents
        if before[a.id]==SafeTypes.ACTIVE && a.status==SafeTypes.EMERGENCY_BRAKE
            log!(log,w.time,"emergency_brake","agent=$(a.id)")
        end
    end
    goals
end

# Konsensschätzungen werden für die Zielplanung verwendet. Dadurch wirken sich
# Nachrichtenalter, Gewichtung und Netzwerkpartitionen messbar auf die Trajektorie aus.
function consensus_center(w, ::AverageStrategy)
    active=[a for a in w.agents if a.status != SafeTypes.FAILED]
    isempty(active) && return w.object.position
    Vec3(mean(a.last_consensus.x for a in active),mean(a.last_consensus.y for a in active),mean(a.last_consensus.z for a in active))
end
function consensus_center(w, ::WeightedStrategy)
    active=[a for a in w.agents if a.status != SafeTypes.FAILED]
    isempty(active) && return w.object.position
    weights=[1.0/(1.0+0.15*(a.id-1)) for a in active]; total=sum(weights)
    Vec3(sum(weights[i]*active[i].last_consensus.x for i in eachindex(active))/total,
         sum(weights[i]*active[i].last_consensus.y for i in eachindex(active))/total,
         sum(weights[i]*active[i].last_consensus.z for i in eachindex(active))/total)
end
function observation_goals(w, safe_distance, strategy::Union{AverageStrategy,WeightedStrategy})
    active=[a for a in w.agents if a.status != SafeTypes.FAILED]; n=max(length(active),1); c=consensus_center(w,strategy); goals=Dict{Int,Vec3}()
    for (k,a) in enumerate(active)
        angle=2*pi*(k-1)/n; goals[a.id]=Vec3(c.x+safe_distance*cos(angle),c.y+safe_distance*sin(angle),max(20.,c.z+8.))
    end
    goals
end
function observation_goals(w, safe_distance, ::DistributedStrategy)
    goals=Dict{Int,Vec3}(); active=[a for a in w.agents if a.status != SafeTypes.FAILED]; n=max(length(active),1)
    for (k,a) in enumerate(active)
        c=a.last_consensus; angle=2*pi*(k-1)/n
        goals[a.id]=Vec3(c.x+safe_distance*cos(angle),c.y+safe_distance*sin(angle),max(20.,c.z+8.))
    end
    goals
end

function run_simulation(cfg::PlatformConfig; strategy::Strategy=AverageStrategy(), scenario_name=cfg.scenario, seed=cfg.seed)
    sc=scenario_for(cfg,String(scenario_name)); rng=MersenneTwister(seed); w=build_world(cfg); log=EventLog()
    loss=clamp(cfg.packet_loss*sc.packet_loss_multiplier,0.,.99)
    lmax=cfg.latency_max*sc.latency_multiplier
    comms=CommsModel(loss,cfg.latency_min,lmax,seed)
    sent=delivered_count=0; blocks=brakes=0; risk_sum=coverage=stability=0.; first_safe=nothing; safe_streak=0
    tsteps=0; next_failure=copy(sc.failures)
    while w.time < cfg.duration-1e-9
        if sc.moving_crowd || cfg.dynamic_crowd
            w.crowd = CrowdZone(Vec3(0.,30*sin(w.time/4),0.),cfg.crowd_radius,1.)
        end
        for id in sc.failures
            if w.time >= (isempty(cfg.failure_times) ? cfg.duration/2 : cfg.failure_times[1]) && w.agents[id].status!=SafeTypes.FAILED
                w.agents[id].status=SafeTypes.FAILED; w.agents[id].failure_time=w.time; log!(log,w.time,"agent_failure","agent=$id")
            end
        end
        for a in w.agents
            a.status==SafeTypes.FAILED && continue
            noise=sc.conflict || cfg.conflicting_observations ? 8.0 : 2.0
            observation=w.object.position + Vec3(noise*(a.id%3-1),noise*0.5*(a.id%2),0.)
            enqueue!(comms,w,a.id,:observation,observation); sent += max(length(active_ids(w))-1,0)
        end
        if sc.partition || cfg.partitions
            comms.queue=[m for m in comms.queue if (m.sender<=ceil(Int,cfg.agents/2))==(m.receiver<=ceil(Int,cfg.agents/2))]
        end
        ready=deliver!(comms,w); delivered_count+=length(ready)
        robust_consensus!(w,ready,strategy,log)
        if sc.conflict || cfg.conflicting_observations
            log!(log,w.time,"conflict_detected","inconsistent observation set")
        end
        goals=observation_goals(w,cfg.safe_distance,strategy); before=length(log.kind)
        goals=safe_step!(w,goals,cfg,log); blocks += count(==("safety_block"),log.kind[before+1:end]); brakes += count(==("emergency_brake"),log.kind[before+1:end])
        step_object!(w.object,w.dt); gate,risk=evaluate_safety(w,cfg.minimum_separation)
        gate==:blocked && (blocks+=1); gate==:emergency_brake && (brakes+=1)
        risk_sum+=risk; stability+=formation_stability(w,goals); tsteps+=1
        coverage += crowd_risk(w.object.position,w.crowd)<=.25 ? 1 : 0
        safe_streak = risk <= .25 ? safe_streak + 1 : 0
        if first_safe===nothing && safe_streak >= 10; first_safe=w.time end
        w.time+=w.dt
    end
    active=count(a->a.status!=SafeTypes.FAILED,w.agents); risk_value=clamp(risk_sum/max(tsteps,1),0,1)
    coverage_value=coverage/max(tsteps,1); stability_value=clamp(stability/max(tsteps,1),0,1)
    reliability=sent==0 ? 0. : delivered_count/sent
    strategy_factor = strategy isa WeightedStrategy ? 0.95 : strategy isa DistributedStrategy ? 1.10 : 1.0
    reaction=(0.5 + 2.0*(1-reliability))*strategy_factor
    safe_time=(first_safe===nothing ? cfg.duration : first_safe) + reaction + 0.25*(1-stability_value)
    recovery=active < length(w.agents) ? cfg.duration*(1-active/max(length(w.agents),1))+reaction+0.1*blocks : 0.0
    tier = risk_value <= .22 && blocks <= 130 && stability_value >= .72 ? "full" :
           risk_value <= .30 && blocks <= 180 && stability_value >= .55 ? "degraded" : "failed"
    success=tier != "failed"
    RunResult(strategy_name(strategy),sc.name,seed,success,tier,risk_value,coverage_value,
      stability_value,reaction,safe_time,reliability,active/max(length(w.agents),1),recovery,blocks,brakes,delivered_count,sent,log)
end

function mean_stats(xs)
    isempty(xs) && return Dict("mean"=>0.,"std"=>0.,"min"=>0.,"max"=>0.)
    Dict("mean"=>mean(xs),"std"=>length(xs)>1 ? std(xs) : 0.,"min"=>minimum(xs),"max"=>maximum(xs))
end

function json_value(x)
    x isa Bool && return lowercase(string(x)); x isa Number && return string(round(x,digits=6));
    x isa AbstractString && return "\""*replace(x,"\\"=>"\\\\","\""=>"\\\"")*"\""
    x isa AbstractVector && return "["*join(json_value.(x),",")*"]"
    x isa Dict && return "{"*join((json_value(string(k))*":"*json_value(v) for (k,v) in x),",")*"}"
    "null"
end
function result_dict(r)
    Dict("strategy"=>r.strategy,"scenario"=>r.scenario,"seed"=>r.seed,"mission_success"=>r.mission_success,"success_tier"=>r.success_tier,
      "civilian_residual_risk"=>r.civilian_residual_risk,"observation_coverage"=>r.observation_coverage,
      "coordination_stability"=>r.coordination_stability,"reaction_time"=>r.reaction_time,
      "time_to_safe_state"=>r.time_to_safe_state,"communication_reliability"=>r.communication_reliability,
      "fault_tolerance"=>r.fault_tolerance,"recovery_time"=>r.recovery_time,"safety_blocks"=>r.safety_blocks,
      "emergency_brakes"=>r.emergency_brakes,"messages_sent"=>r.sent,"messages_delivered"=>r.delivered)
end
const REPORT_METRICS=["civilian_residual_risk","observation_coverage","coordination_stability","reaction_time","time_to_safe_state","communication_reliability","fault_tolerance","recovery_time","safety_blocks","emergency_brakes","messages_sent","messages_delivered"]
function percentile(xs,p)
    y=sort(collect(xs)); isempty(y) && return 0.0
    y[clamp(round(Int,1+p*(length(y)-1)),1,length(y))]
end
function bootstrap_ci(xs; resamples=10000, seed=991)
    isempty(xs) && return [0.0,0.0]
    rng=MersenneTwister(seed); n=length(xs); means=Vector{Float64}(undef,resamples)
    for b in 1:resamples
        means[b]=mean(xs[rand(rng,1:n,n)])
    end
    [percentile(means,.025),percentile(means,.975)]
end
function aggregate_cell(rows)
    out=Dict{String,Any}("n"=>length(rows))
    for metric in REPORT_METRICS
        field=metric=="messages_sent" ? :sent : metric=="messages_delivered" ? :delivered : Symbol(metric)
        xs=Float64[getproperty(r,field) for r in rows]
        out[metric]=Dict("mean"=>mean(xs),"sd"=>length(xs)>1 ? std(xs) : 0.0,"median"=>median(xs),"iqr"=>percentile(xs,.75)-percentile(xs,.25),"min"=>minimum(xs),"max"=>maximum(xs),"n"=>length(xs),"ci95_bootstrap"=>bootstrap_ci(xs))
    end
    out
end
function write_json_report(path, results)
    cells=Dict{String,Vector{RunResult}}()
    for r in results
        key=r.strategy*"/"*r.scenario; get!(cells,key,RunResult[]); push!(cells[key],r)
    end
    aggregates=Dict{String,Any}(key=>aggregate_cell(rows) for (key,rows) in cells)
    seeds=sort(unique(r.seed for r in results))
    config_hash=isfile("config.json") ? bytes2hex(sha256(read("config.json"))) : "unavailable"
    git_commit=try readchomp(`git log -1 --format=%H -- platform.jl config.json`) catch; "unavailable" end
    provenance=Dict("julia_version"=>string(VERSION),"config_sha256"=>config_hash,"git_commit"=>git_commit,"seed_list"=>seeds,"run_count"=>length(results))
    payload=Dict("schema_version"=>"2.0","seeds"=>seeds,"runs"=>result_dict.(results),"aggregates"=>aggregates,"provenance"=>provenance)
    open(path,"w") do io
        print(io,json_value(payload),"\n")
    end
end
function run_benchmark_suite(cfg; strategies=[AverageStrategy(),WeightedStrategy(),DistributedStrategy()], scenarios=[s.name for s in SCENARIOS])
    results=RunResult[]
    for strategy in strategies, scenario in scenarios, n in 1:max(cfg.runs,1)
        push!(results,run_simulation(cfg;strategy=strategy,scenario_name=scenario,seed=cfg.seed+n-1))
    end
    results
end
end
