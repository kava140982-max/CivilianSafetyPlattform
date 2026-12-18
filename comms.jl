module SafeComms
using Random
using ..SafeTypes
export CommsModel, enqueue!, deliver!, active_ids

mutable struct CommsModel
    packet_loss::Float64
    latency_min::Float64
    latency_max::Float64
    queue::Vector{Message}
    rng::MersenneTwister
    seed::Int
    deterministic_trace::Bool
    round_index::Int
end

CommsModel(loss, lmin, lmax, seed=42; deterministic_trace=false) =
    CommsModel(loss,lmin,lmax,Message[],MersenneTwister(seed),Int(seed),deterministic_trace,0)
active_ids(w::World) = [a.id for a in w.agents if a.status != SafeTypes.FAILED]
set_round!(c::CommsModel, round::Int) = (c.round_index = round)

function trace_uniform(c::CommsModel, sender::Int, receiver::Int, draw::Int)
    value = UInt64(c.seed)
    for component in (c.round_index, sender, receiver, draw)
        value = xor(value, UInt64(component) * 0x9e3779b97f4a7c15)
        value += 0x9e3779b97f4a7c15
        value = (value ⊻ (value >> 30)) * 0xbf58476d1ce4e5b9
        value = (value ⊻ (value >> 27)) * 0x94d049bb133111eb
        value = value ⊻ (value >> 31)
    end
    Float64(value) / 18446744073709551616.0
end

function enqueue!(c::CommsModel, w::World, sender::Int, kind::Symbol, payload::Vec3)
    for receiver in active_ids(w)
        receiver == sender && continue
        loss_draw = c.deterministic_trace ? trace_uniform(c, sender, receiver, 0) : rand(c.rng)
        loss_draw < c.packet_loss && continue
        latency_draw = c.deterministic_trace ? trace_uniform(c, sender, receiver, 1) : rand(c.rng)
        latency = c.latency_min + latency_draw*(c.latency_max-c.latency_min)
        push!(c.queue, Message(sender,receiver,w.time,w.time+latency,kind,payload))
    end
end

function deliver!(c::CommsModel, w::World)
    ready = Message[]
    waiting = Message[]
    for m in c.queue
        m.deliver_at <= w.time ? push!(ready,m) : push!(waiting,m)
    end
    c.queue = waiting
    ready
end

end
