local base_path = "/"

function string.starts(String, Starts)
  any_start_with = false
  for i, Start in ipairs(Starts) do
    any_start_with = any_start_with or string.sub(String,1,string.len(Starts[i]))==Starts[i]
  end
  return any_start_with
end

function fix_path (path)
  if base_path == "/" or string.starts(path, {"/", "www.", "http", "file://", "#", "mailto:"}) then
    return path
  else
    return base_path .. "/" .. path
  end
end

function Meta(meta)
  base_path = tostring(meta.base_path or "/")
end

function Link (element)
  element.target = fix_path(element.target)
  return element
end

function Image (element)
  element.src = fix_path(element.src)
  return element
end

-- Hide magic pattern symbols  ^ $ ( ) % . [ ] * + - ?
function plain(strTxt)
  local strMagic = "([%^%$%(%)%%%.%[%]%*%+%-%?])"
  -- Prefix every magic pattern character with a % escape character,
  -- where %% is the % escape, and %1 is the original character capture.
  strTxt = tostring(strTxt or ""):gsub(strMagic,"%%%1")
  return strTxt
end -- function plain

function RawInline (element)
  if element.format == 'html' then
    -- capture src attribute and its value
    _, _, key, value = string.find(element.text, '(src)%s*=%s?"([^"]+)"')
    local fixed = fix_path(value)
    -- escape % characters in fixed path
    local safe_fixed = fixed:gsub("%%", "%%%%")
    -- replace the relative path with the absolute one
    element.text = element.text:gsub(plain(value), safe_fixed, 1)
    return element
  end
end

function RawBlock (element)
  if element.format == 'html' then
    -- capture src attribute and its value
    _, _, key, value = string.find(element.text, '(src)%s*=%s?"([^"]+)"')
    local fixed = fix_path(value)
    -- escape % characters in fixed path
    local safe_fixed = fixed:gsub("%%", "%%%%")
    -- replace the relative path with the absolute one
    element.text = element.text:gsub(plain(value), safe_fixed, 1)
    return element
  end
end

return {
  {Meta = Meta},
  {Link = Link},
  {Image = Image},
  {RawInline = RawInline},
  {RawBlock = RawBlock}
}
