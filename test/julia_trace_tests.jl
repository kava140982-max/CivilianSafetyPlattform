using Test
using JSON3
include(joinpath(@__DIR__, "..", "scripts", "julia_trace.jl"))

const TRACE_ROOT = normpath(joinpath(@__DIR__, ".."))
const CANONICAL_SCENARIO = joinpath(TRACE_ROOT, "examples", "canonical_trace_scenario.json")

@testset "Julia D2 trace adapter" begin
    scenario = JSON3.read(read(CANONICAL_SCENARIO, String))
    trace = JuliaTraceAdapter.run_trace(scenario)
    @test trace["schema"] == "civilian-safety-trace/1.0"
    @test trace["engine"] == "julia"
    @test trace["scenario_id"] == "canonical_normal"
    @test length(trace["steps"]) == 10
    @test trace["steps"][end]["failed_agents"] == [3]
    @test trace["steps"][end]["risk_values"]["civilian_risk"] == 0.36901
    @test trace == JuliaTraceAdapter.run_trace(scenario)
    @test_throws ArgumentError JuliaTraceAdapter.run_trace(merge(Dict{String,Any}(String(k)=>v for (k,v) in pairs(scenario)), Dict("seed"=>"bad")))
    bad_event = JSON3.read(JSON3.write(scenario), Dict{String,Any})
    bad_event["failure_events"][1]["agent_id"] = true
    @test_throws ArgumentError JuliaTraceAdapter.run_trace(bad_event)
    bad_rule = JSON3.read(JSON3.write(scenario), Dict{String,Any})
    bad_rule["expected_safety_rules"][1]["description"] = ""
    @test_throws ArgumentError JuliaTraceAdapter.run_trace(bad_rule)
    mktempdir() do dir
        first = joinpath(dir, "first.json")
        second = joinpath(dir, "second.json")
        JuliaTraceAdapter.write_trace(trace, first)
        JuliaTraceAdapter.write_trace(JuliaTraceAdapter.run_trace(scenario), second)
        @test read(first) == read(second)
    end
end

@testset "Cross-language deterministic communication draws" begin
    model = JuliaTraceAdapter.C.CommsModel(0.2, 0.01, 0.2, 1; deterministic_trace=true)
    JuliaTraceAdapter.C.set_round!(model, 0)
    @test JuliaTraceAdapter.C.trace_uniform(model, 1, 2, 0) ≈ 0.29119026848507173 atol=1e-15
    @test JuliaTraceAdapter.C.trace_uniform(model, 1, 2, 1) ≈ 0.24042076856692846 atol=1e-15
end
