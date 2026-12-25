---@diagnostic disable: duplicate-set-field
local resourceName = 'nextgenfivem_appearance'
if not BridgeLateLoad.Preferred(resourceName, BridgeLateLoad.Clothing) then return end
Clothing = Clothing or {}

local PROP_SLOTS = { [0] = true, [1] = true, [2] = true, [6] = true, [7] = true }

---Apply skin data to a ped
---@param ped number
---@param skinData table
---@return boolean
function Clothing.SetAppearance(ped, skinData)
    if type(skinData) ~= 'table' then return false end
    local components, props = {}, {}
    for _, v in pairs(skinData.components or {}) do
        local drawable = tonumber(v.drawable) or -1
        if v.component_id and drawable >= 0 then
            components[#components + 1] = { component_id = v.component_id, drawable = drawable, texture = tonumber(v.texture) or 0 }
        end
    end
    for _, v in pairs(skinData.props or {}) do
        if PROP_SLOTS[v.prop_id] then
            props[#props + 1] = { prop_id = v.prop_id, drawable = tonumber(v.drawable) or -1, texture = tonumber(v.texture) or 0 }
        end
    end

    if GetResourceState(resourceName) == 'started' then
        exports.nextgenfivem_appearance:setPedComponents(ped, components)
        exports.nextgenfivem_appearance:setPedProps(ped, props)
        return true
    end

    for _, v in ipairs(components) do
        SetPedComponentVariation(ped, v.component_id, v.drawable, v.texture, 0)
    end
    for _, v in ipairs(props) do
        if v.drawable < 0 then
            ClearPedProp(ped, v.prop_id)
        else
            SetPedPropIndex(ped, v.prop_id, v.drawable, v.texture, true)
        end
    end
    return true
end

function Clothing.OpenMenu()
    TriggerEvent('nextgenfivem_appearance:openClothingMenu')
end

---This will get the name of the in use resource.
---@return string
Clothing.GetResourceName = function()
    return resourceName
end
