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
end

CommsModel(loss, lmin, lmax, seed=42) = CommsModel(loss,lmin,lmax,Message[],MersenneTwister(seed))
active_ids(w::World) = [a.id for a in w.agents if a.status != SafeTypes.FAILED]

function enqueue!(c::CommsModel, w::World, sender::Int, kind::Symbol, payload::Vec3)
    for receiver in active_ids(w)
        receiver == sender && continue
        rand(c.rng) < c.packet_loss && continue
        latency = c.latency_min + rand(c.rng)*(c.latency_max-c.latency_min)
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
