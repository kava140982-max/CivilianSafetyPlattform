include(joinpath(@__DIR__,"..","platform.jl"))
using .CivilianSafetyPlatform
cfg=load_config(joinpath(@__DIR__,"..","config.json"))
results=run_benchmark_suite(cfg)
write_json_report(joinpath(@__DIR__,"..","report.json"),results)
println("reproduced ",length(results)," runs with seeds ",sort(unique(r.seed for r in results)))
