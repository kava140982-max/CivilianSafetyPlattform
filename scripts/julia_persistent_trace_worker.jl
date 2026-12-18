using JSON3
include(joinpath(@__DIR__, "julia_trace.jl"))
const scenario = JSON3.read(read(ENV["CSP_SCENARIO"], String))
println("READY")
flush(stdout)
for line in eachline(stdin)
    line == "STOP" && break
    isempty(line) && continue
    trace = JuliaTraceAdapter.run_trace(scenario)
    println(length(trace["steps"]))
    flush(stdout)
end
