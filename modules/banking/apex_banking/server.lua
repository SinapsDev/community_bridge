---@diagnostic disable: duplicate-set-field
if GetResourceState('apex_banking') == 'missing' then return end
Banking = Banking or {}

local apex_banking = exports['apex_banking']

---This will get the name of the Managment system being being used.
---@return string
Banking.GetManagmentName = function()
    return 'apex_banking'
end

---This will get the name of the in use resource.
---@return string
Banking.GetResourceName = function()
    return 'apex_banking'
end

---This will return the balance of the job treasury, or false when the bank does not know the job
---@param account string
---@return number|boolean
Banking.GetAccountMoney = function(account)
    if GetResourceState('apex_banking') ~= 'started' then return false end
    return tonumber((apex_banking:GetSocietyBalance(account))) or false
end

-- Apex answers with the new balance, or false and a reason (not_found, no_funds).
local function moveResult(balance, reason)
    if not balance then return balance, reason end
    return true
end

---This will add money to the specified account of the passed amount
---@param account string
---@param amount number
---@param reason string
---@return boolean
Banking.AddAccountMoney = function(account, amount, reason)
    if GetResourceState('apex_banking') ~= 'started' then return false, 'not_started' end
    return moveResult(apex_banking:AddSocietyMoney(account, amount, reason))
end

---This will remove money from the specified account of the passed amount
---@param account string
---@param amount number
---@param reason string
---@return boolean
Banking.RemoveAccountMoney = function(account, amount, reason)
    if GetResourceState('apex_banking') ~= 'started' then return false, 'not_started' end
    return moveResult(apex_banking:RemoveSocietyMoney(account, amount, reason))
end

return Banking
