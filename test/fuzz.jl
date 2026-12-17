using Test
include(joinpath(@__DIR__,"..","platform.jl"))
using .CivilianSafetyPlatform

@testset "Deterministic property fuzzing" begin
    for seed in 1:1000
        agents=2+mod(seed,8)
        cfg=PlatformConfig(agents=agents,duration=.5,dt=.1,seed=seed,runs=1,packet_loss=mod(seed,90)/100)
        r=run_simulation(cfg;strategy=DistributedStrategy(),scenario_name="normal",seed=seed)
        @test r.delivered <= r.sent
        @test 0 <= r.civilian_residual_risk <= 1
        @test 0 <= r.observation_coverage <= 1
        @test 0 <= r.coordination_stability <= 1
        r2=run_simulation(cfg;strategy=DistributedStrategy(),scenario_name="normal",seed=seed)
        @test r.civilian_residual_risk == r2.civilian_residual_risk
        @test r.safety_blocks == r2.safety_blocks
    end
end
