module SafeTypes

export Vec3, vnorm, distance, AgentStatus, Agent, AerialObject, CrowdZone, NoFlyZone,
       SafeZone, World, Message, MissionMetrics

struct Vec3
    x::Float64
    y::Float64
    z::Float64
end
Base.:+(a::Vec3, b::Vec3) = Vec3(a.x+b.x, a.y+b.y, a.z+b.z)
Base.:-(a::Vec3, b::Vec3) = Vec3(a.x-b.x, a.y-b.y, a.z-b.z)
Base.:*(k::Float64, a::Vec3) = Vec3(k*a.x, k*a.y, k*a.z)
Base.:/(a::Vec3, k::Float64) = Vec3(a.x/k, a.y/k, a.z/k)
vnorm(a::Vec3) = sqrt(a.x^2 + a.y^2 + a.z^2)
distance(a::Vec3, b::Vec3) = vnorm(a-b)
unit(a::Vec3) = vnorm(a) < 1e-9 ? Vec3(0,0,0) : a / vnorm(a)

@enum AgentStatus ACTIVE FAILED EMERGENCY_BRAKE

mutable struct Agent
    id::Int
    position::Vec3
    velocity::Vec3
    status::AgentStatus
    last_consensus::Vec3
    failure_time::Union{Nothing,Float64}
end

mutable struct AerialObject
    position::Vec3
    velocity::Vec3
    radius::Float64
    monitored::Bool
end

struct CrowdZone
    center::Vec3
    radius::Float64
    density::Float64
end

struct NoFlyZone
    center::Vec3
    radius::Float64
    altitude_min::Float64
    altitude_max::Float64
end

struct SafeZone
    center::Vec3
    radius::Float64
end

mutable struct World
    time::Float64
    dt::Float64
    agents::Vector{Agent}
    object::AerialObject
    crowd::CrowdZone
    nofly::Vector{NoFlyZone}
    safe_zones::Vector{SafeZone}
    warnings_issued::Int
    evacuation_level::Float64
end

struct Message
    sender::Int
    receiver::Int
    sent_at::Float64
    deliver_at::Float64
    kind::Symbol
    payload::Vec3
end

mutable struct MissionMetrics
    mission_success::Bool
    civilian_risk_score::Float64
    coordination_stability::Float64
    resilience_score::Float64
    time_to_safe_state::Float64
    emergency_brakes::Int
    safety_blocks::Int
end

end
