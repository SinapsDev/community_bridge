---@diagnostic disable: duplicate-set-field
local resourceName = 'nextgenfivem_appearance'
if not BridgeLateLoad.Preferred(resourceName, BridgeLateLoad.Clothing) then return end
Clothing = Clothing or {}
Clothing.Players = {}

Callback = Callback or Require("lib/callback/shared/callback.lua")

local LOOK_TIMEOUT = 5000

---This will get the name of the in use resource.
---@return string
Clothing.GetResourceName = function()
    return resourceName
end

-- NextGen stores drawables per clothing pack, so the look is read from the ped, where they are plain GTA indexes.
local function readWornLook(src)
    local p, done = promise.new(), false
    local function finish(look)
        if done then return end
        done = true
        p:resolve(type(look) == 'table' and look or false)
    end
    Callback.Trigger('community_bridge:cb:GetAppearance', src, finish)
    SetTimeout(LOOK_TIMEOUT, finish)
    return Citizen.Await(p) or nil
end

local function getSavedLook(src)
    if GetResourceState(resourceName) ~= 'started' then return end
    local identifier = Bridge.Framework.GetPlayerIdentifier(src)
    return identifier and exports.nextgenfivem_appearance:getCharacterSkin(identifier) or nil
end

--- Returns the look the player wears, the look saved by NextGen Appearance and the model
---@param src number The server ID of the player
---@return table|nil The player's full appearance data or nil if not found
function Clothing.GetFullAppearanceData(src)
    src = src and tonumber(src)
    assert(src, "src is nil")
    local converted = readWornLook(src)
    if not converted then return end
    local cached = Clothing.Players[src]
    return {
        model = converted.model,
        skin = getSavedLook(src),
        converted = converted,
        backup = cached and cached.backup,
    }
end

--- Retrieves the appearance the player wears right now
---@param src number The server ID of the player
---@param fullData boolean Optional - If true, returns the full data object including skin and model
---@return table|nil The player's converted appearance data or full appearance data if fullData=true
function Clothing.GetAppearance(src, fullData)
    if fullData then return Clothing.GetFullAppearanceData(src) end
    src = src and tonumber(src)
    assert(src, "src is nil")
    return readWornLook(src)
end

local function putSlots(slots, list, idKey)
    for _, v in pairs(list or {}) do
        local id, drawable = v[idKey], tonumber(v.drawable) or -1
        if id and (idKey == 'prop_id' or drawable >= 0) then
            slots[tostring(id)] = nil
            slots[id] = { drawable = drawable, texture = tonumber(v.texture) or 0 }
        end
    end
    return slots
end

-- NextGen refuses a look with garments the player has not paid for.
local function saveLook(src, data)
    local look = getSavedLook(src)
    if type(look) ~= 'table' then return false end
    look.components = putSlots(look.components or {}, data.components, 'component_id')
    look.props = putSlots(look.props or {}, data.props, 'prop_id')
    return exports.nextgenfivem_appearance:AppearanceSaveFor(src, look) == true
end

--- Sets a player's appearance based on the provided data
---@param src number The server ID of the player
---@param data table The appearance data to apply
---@param updateBackup boolean Whether to update the backup appearance data
---@param save boolean Whether to save the look as the player's own
---@return table|nil The updated player appearance data or nil if failed
function Clothing.SetAppearance(src, data, updateBackup, save)
    src = src and tonumber(src)
    assert(src, "src is nil")
    if type(data) ~= 'table' then return end
    local cached = Clothing.Players[src]
    if not cached or updateBackup then
        local worn = readWornLook(src)
        if not worn then return end
        cached = { backup = worn }
        Clothing.Players[src] = cached
    end
    cached.model = GetEntityModel(GetPlayerPed(src))
    cached.converted = data
    if save then cached.saved = saveLook(src, data) end
    TriggerClientEvent('community_bridge:client:SetAppearance', src, data)
    return cached
end

--- Reverts a player's appearance to their backup appearance
---@param src number The server ID of the player
---@return table|nil Returns the applied appearance data or nil if there is no backup
function Clothing.Revert(src)
    src = src and tonumber(src)
    assert(src, "src is nil")
    local cached = Clothing.Players[src]
    if not cached then return end
    local reverted = Clothing.SetAppearance(src, cached.backup)
    Clothing.Players[src] = nil
    return reverted
end

function Clothing.OpenMenu(src)
    src = src and tonumber(src)
    assert(src, "src is nil")
    TriggerClientEvent('nextgenfivem_appearance:openClothingMenu', src)
end

AddEventHandler('community_bridge:Server:OnPlayerUnload', function(src)
    src = src and tonumber(src)
    if src then Clothing.Players[src] = nil end
end)

AddEventHandler('playerDropped', function()
    Clothing.Players[source] = nil
end)

Callback.Register('community_bridge:cb:GetAppearance', function(source)
    return Clothing.GetAppearance(source)
end)
