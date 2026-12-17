include("platform.jl")
using .CivilianSafetyPlatform

config_path = get(ARGS, 1, "config.json")
out_path = get(ARGS, 2, "report.json")
cfg = load_config(config_path)
results = run_benchmark_suite(cfg)
write_json_report(out_path, results)
println("Benchmark abgeschlossen: ", length(results), " Läufe")
println("Bericht geschrieben: ", out_path)
println("Erfolgreiche Läufe: ", count(r -> r.mission_success, results), "/", length(results))
