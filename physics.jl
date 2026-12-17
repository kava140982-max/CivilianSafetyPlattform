module SafePhysics
using ..SafeTypes
export step_object!, step_agents!, crowd_risk, predicted_risk, inside, nearest_safe_zone

inside(p::Vec3, c::Vec3, r::Float64) = distance(p,c) <= r

function step_object!(o::AerialObject, dt::Float64)
    o.position = o.position + dt * o.velocity
end

function step_agents!(w::World, desired::Dict{Int,Vec3})
    for a in w.agents
        a.status == SafeTypes.FAILED && continue
        goal = get(desired, a.id, a.position)
        direction = goal - a.position
        max_speed = 12.0
        a.velocity = vnorm(direction) < 0.2 ? Vec3(0,0,0) : min(1.0, max_speed* w.dt / max(vnorm(direction),1e-9)) * direction / w.dt
        a.position = a.position + w.dt * a.velocity
        if any(z -> inside(a.position,z.center,z.radius) && a.position.z >= z.altitude_min && a.position.z <= z.altitude_max, w.nofly)
            a.status = SafeTypes.EMERGENCY_BRAKE
            a.velocity = Vec3(0,0,0)
        end
    end
end

function crowd_risk(p::Vec3, crowd::CrowdZone)
    d = distance(p, crowd.center)
    d >= crowd.radius ? 0.0 : clamp(crowd.density * (1 - d/crowd.radius), 0.0, 1.0)
end

function predicted_risk(o::AerialObject, crowd::CrowdZone, horizon::Float64)
    future = o.position + horizon * o.velocity
    clamp(crowd_risk(future, crowd) * min(1.0, horizon/5), 0.0, 1.0)
end

function nearest_safe_zone(p::Vec3, zones::Vector{SafeZone})
    isempty(zones) && return nothing
    zones[argmin([distance(p,z.center) for z in zones])]
end

end
