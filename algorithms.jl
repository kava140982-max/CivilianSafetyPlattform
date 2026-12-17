module SafeAlgorithms
using Statistics
using ..SafeTypes
using ..SafePhysics
export safety_gate, average_consensus!, observation_goals, formation_stability

# Sicherheitsprinzip: Das Objekt wird nie berührt, blockiert oder gesteuert.
# Drohnen bleiben außerhalb des Mindestabstands und übernehmen nur Beobachtung.
function safety_gate(w::World, proposed::Dict{Int,Vec3}, min_separation::Float64)
    for p in values(proposed)
        crowd_risk(p, w.crowd) > 0.05 && return false, :crowd_risk
        any(z -> inside(p,z.center,z.radius), w.nofly) && return false, :no_fly_zone
    end
    active = [a for a in w.agents if a.status != SafeTypes.FAILED]
    for i in eachindex(active)
        for j in i+1:length(active)
            p1 = get(proposed,active[i].id,active[i].position)
            p2 = get(proposed,active[j].id,active[j].position)
            distance(p1,p2) < min_separation && return false, :separation
        end
    end
    predicted_risk(w.object,w.crowd,3.0) > 0.25 && return false, :predicted_object_risk
    true, :ok
end

function average_consensus!(w::World, delivered::Vector{Message})
    samples = Dict{Int,Vector{Vec3}}(a.id => Vec3[] for a in w.agents if a.status != SafeTypes.FAILED)
    for a in w.agents
        a.status == SafeTypes.FAILED && continue
        push!(samples[a.id], a.last_consensus)
    end
    for m in delivered
        haskey(samples,m.receiver) && push!(samples[m.receiver],m.payload)
    end
    for a in w.agents
        a.status == SafeTypes.FAILED && continue
        xs = get(samples,a.id,Vec3[])
        isempty(xs) && continue
        a.last_consensus = Vec3(mean(q.x for q in xs), mean(q.y for q in xs), mean(q.z for q in xs))
    end
end

function observation_goals(w::World, safe_distance::Float64)
    active = [a for a in w.agents if a.status != SafeTypes.FAILED]
    n = max(length(active),1)
    center = w.object.position
    goals = Dict{Int,Vec3}()
    for (k,a) in enumerate(active)
        angle = 2*pi*(k-1)/n
        goals[a.id] = Vec3(center.x + safe_distance*cos(angle), center.y + safe_distance*sin(angle), max(20.0,center.z+8.0))
    end
    goals
end

function formation_stability(w::World, goals::Dict{Int,Vec3})
    vals = [distance(a.position,get(goals,a.id,a.position)) for a in w.agents if a.status != SafeTypes.FAILED]
    isempty(vals) ? 1.0 : clamp(mean(vals)/50.0,0.0,1.0)
end

end
