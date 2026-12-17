using Test
include(joinpath(@__DIR__,"..","platform.jl"))
using .CivilianSafetyPlatform

@testset "Civilian Safety Platform" begin
    cfg=load_config(joinpath(@__DIR__,"..","config.json"))
    @test cfg.agents == 5
    @test cfg.duration > 0
    @test length(scenario_catalog()) >= 17
    a=run_simulation(cfg; strategy=AverageStrategy(), scenario_name="normal", seed=11)
    b=run_simulation(cfg; strategy=AverageStrategy(), scenario_name="normal", seed=11)
    @test a.civilian_residual_risk == b.civilian_residual_risk
    @test a.observation_coverage == b.observation_coverage
    @test 0 <= a.communication_reliability <= 1
    @test 0 <= a.observation_coverage <= 1
    @test a.sent >= a.delivered
    @test run_simulation(cfg; scenario_name="single_agent_failure").fault_tolerance < 1
    @test run_simulation(cfg; scenario_name="high_packet_loss").communication_reliability < a.communication_reliability
    @test run_simulation(cfg; scenario_name="network_partition").communication_reliability <= a.communication_reliability
    coupled=run_simulation(cfg; scenario_name="coupled_network_failure_high_latency")
    @test coupled.communication_reliability < run_simulation(cfg; scenario_name="high_latency").communication_reliability
    @test coupled.communication_reliability < run_simulation(cfg; scenario_name="network_partition").communication_reliability
    av=run_simulation(cfg; strategy=AverageStrategy(), scenario_name="coupled_network_failure_high_latency")
    we=run_simulation(cfg; strategy=WeightedStrategy(), scenario_name="coupled_network_failure_high_latency")
    di=run_simulation(cfg; strategy=DistributedStrategy(), scenario_name="coupled_network_failure_high_latency")
    @test av.safety_blocks != di.safety_blocks
    @test av.civilian_residual_risk != di.civilian_residual_risk
    @test we.civilian_residual_risk <= av.civilian_residual_risk
    suite=run_benchmark_suite(PlatformConfig(agents=3,duration=1.0,dt=.1,runs=1))
    @test length(suite) == 51
    @test all(r.success_tier in ("full","degraded","failed") for r in suite)
    @test all(r.delivered <= r.sent for r in suite)
    @test all(0 <= r.civilian_residual_risk <= 1 for r in suite)
    @test run_simulation(cfg; seed=4).civilian_residual_risk == run_simulation(cfg; seed=4).civilian_residual_risk
    @test_throws ArgumentError run_simulation(cfg; scenario_name="does_not_exist")
    @test_throws ArgumentError CivilianSafetyPlatform.validate_config(PlatformConfig(duration=1.0, failure_times=[NaN]))
    @test_throws ArgumentError CivilianSafetyPlatform.validate_config(PlatformConfig(duration=1.0, failure_times=[-0.1]))
    @test_throws ArgumentError CivilianSafetyPlatform.validate_config(PlatformConfig(duration=1.0, failure_times=[1.1]))
    mktempdir() do dir
        malformed = joinpath(dir, "malformed.json")
        write(malformed, "{not-json")
        @test_throws ArgumentError load_config(malformed)
        missing_policy = joinpath(dir, "missing-policy.json")
        write(missing_policy, "{\"scenario\":\"normal\"}")
        @test_throws ArgumentError load_config(missing_policy)
        bad_packet_loss = joinpath(dir, "bad-loss.json")
        write(bad_packet_loss, replace(read(joinpath(@__DIR__, "..", "config.json"), String), "\"packet_loss\": 0.20" => "\"packet_loss\": 1.2"))
        @test_throws ArgumentError load_config(bad_packet_loss)
    end
end
