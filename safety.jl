module SafetyGates
using ..SafeTypes
using ..SafePhysics
export evaluate_safety, compute_risk

function compute_risk(w::World)
    object_risk = predicted_risk(w.object,w.crowd,3.0)
    active = [a for a in w.agents if a.status != SafeTypes.FAILED]
    drone_risk = isempty(active) ? 0.0 : maximum(crowd_risk(a.position,w.crowd) for a in active)
    clamp(max(object_risk,drone_risk),0.0,1.0)
end

function evaluate_safety(w::World, min_separation::Float64)
    risk = compute_risk(w)
    close_pair = false
    active = [a for a in w.agents if a.status != SafeTypes.FAILED]
    for i in eachindex(active), j in i+1:length(active)
        if distance(active[i].position,active[j].position) < min_separation
            close_pair = true
            active[i].status = SafeTypes.EMERGENCY_BRAKE
            active[j].status = SafeTypes.EMERGENCY_BRAKE
        end
    end
    risk > 0.25 ? (:blocked, risk) : close_pair ? (:emergency_brake, risk) : (:clear, risk)
end

# Erfolg bedeutet ausschließlich: Familienzone bleibt sicher und das Objekt ist
# überwacht bzw. außerhalb des Schutzbereichs. Kein Abschuss und keine Kollision.
function mission_success(w::World, elapsed::Float64, max_time::Float64)
    safe = predicted_risk(w.object,w.crowd,3.0) <= 0.25
    outside = crowd_risk(w.object.position,w.crowd) <= 0.05
    safe && (outside || elapsed >= max_time)
end

end
