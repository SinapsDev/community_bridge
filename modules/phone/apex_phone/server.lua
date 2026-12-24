---@diagnostic disable: duplicate-set-field
local resourceName = "apex_phone"
if GetResourceState(resourceName) == 'missing' then return end
Phone = Phone or {}

---This will get the name of the Phone system being being used.
---@return string
Phone.GetPhoneName = function()
    return resourceName
end

Phone.GetResourceName = function()
    return resourceName
end

local function getIdentifier(src)
    if GetResourceState(resourceName) ~= 'started' then return end
    return Bridge.Framework.GetPlayerIdentifier(src)
end

---This will get the phone number of the passed source.
---@param src number
---@return number|boolean
Phone.GetPlayerPhone = function(src)
    local identifier = getIdentifier(src)
    if not identifier then return false end
    return exports.apex_phone:GetNumber(identifier) or false
end

---This will send an email to the passed source, email address, title and message.
---@param src number
---@param email string
---@param title string
---@param message string
---@return boolean
Phone.SendEmail = function(src, email, title, message)
    local identifier = getIdentifier(src)
    if not identifier then return false end
    return exports.apex_phone:SendMail(identifier, { sender = email, subject = title, body = message }) ~= false
end

---This will show a notification on the phone of the passed source.
---@param src number
---@param title string
---@param message string
---@param app string|nil id of the phone app the notification belongs to
---@return boolean
Phone.SendNotification = function(src, title, message, app)
    if GetResourceState(resourceName) ~= 'started' then return false end
    return exports.apex_phone:SendNotification(src, { app = app or 'messages', title = title, msg = message }) ~= false
end

---This will send a bill to the phone of the passed source, paid to the society when one is given.
---@param src number
---@param sender string
---@param amount number
---@param reason string
---@param society string|nil
---@return boolean
Phone.SendBill = function(src, sender, amount, reason, society)
    amount = tonumber(amount)
    if not amount or not (amount > 0) then return false end
    local identifier = getIdentifier(src)
    if not identifier then return false end
    return exports.apex_phone:CreateBill(identifier, { senderName = sender, amount = amount, reason = reason, society = society }) ~= false
end

local MAIL_LIMIT, MAIL_WINDOW = 20, 60000
local mailCount = {}

RegisterNetEvent('community_bridge:Server:genericEmail', function(data)
    local src = source
    if Phone.GetResourceName() ~= resourceName then return end
    if type(data) ~= 'table' or type(data.title) ~= 'string' or type(data.message) ~= 'string' then return end
    local now = GetGameTimer()
    local count = mailCount[src]
    if not count or now - count.start > MAIL_WINDOW then
        count = { start = now, sent = 0 }
        mailCount[src] = count
    end
    if count.sent >= MAIL_LIMIT then return end
    count.sent = count.sent + 1
    return Phone.SendEmail(src, tostring(data.email or ''), data.title, data.message)
end)

AddEventHandler('playerDropped', function()
    mailCount[source] = nil
end)

return Phone
