---@diagnostic disable: duplicate-set-field
Phone = Phone or {}

---This will get the name of the Phone system being being used.
---@return string
Phone.GetPhoneName = function()
    return 'default'
end

Phone.GetResourceName = function()
    return "default"
end

---This will get the phone number of the passed source.
---@param src number
---@return number|boolean
Phone.GetPlayerPhone = function(src)
    return false, print('^6 There is no phone bridged in community_bridge. ^0')
end

---This will send an email to the passed source, email address, title and message.
---@param src number
---@param email string
---@param title string
---@param message string
---@return boolean
Phone.SendEmail = function(src, email, title, message)
    return false, print('^6 There is no phone bridged in community_bridge. ^0')
end

---This will show a notification on the phone of the passed source.
---@param src number
---@param title string
---@param message string
---@param app string|nil id of the phone app the notification belongs to
---@return boolean
Phone.SendNotification = function(src, title, message, app)
    return false, print('^6 The phone you are using does not support this function. ^0')
end

---This will send a bill to the phone of the passed source, paid to the society when one is given.
---@param src number
---@param sender string
---@param amount number
---@param reason string
---@param society string|nil
---@return boolean
Phone.SendBill = function(src, sender, amount, reason, society)
    return false, print('^6 The phone you are using does not support this function. ^0')
end

return Phone