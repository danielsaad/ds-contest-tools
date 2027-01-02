local function record_pdf_image(src)
    local manifest_path = os.getenv("DSCT_MOJ_PDF_LIST")
    if not manifest_path or manifest_path == "" then
        return
    end
    local f = io.open(manifest_path, "a")
    if f then
        f:write(src .. "\n")
        f:close()
    end
end

function Image(el)
    -- Remove Pandoc's synthetic "image" alt-text when no real caption is present
    if pandoc.utils.stringify(el.caption) == "image" then
        el.caption = pandoc.Inlines {}
    end
    -- Rewrite local PDF image references to PNG and record them for conversion
    if el.src and not el.src:match("^%a[%w%+%-%.]*://") then
        local stem = el.src:match("^(.+)%.[pP][dD][fF]$")
        if stem then
            record_pdf_image(el.src)
            el.src = stem .. ".png"
        end
    end
    local width = el.attributes["width"]
    if width then
        -- Match .3\textwidth, 0.3\textwidth, .75\textwidth, etc.
        local value = width:match("^([%d%.]+)\\textwidth$")
        if value then
            local number = tonumber(value)
            if number then
                el.attributes["width"] = tostring(number * 100) .. "%"
            end
        end
    end
    return el
end

function Figure(el)
    -- Unwrap figures without \caption{} so Pandoc's markdown writer does not
    -- synthesize ![image](...) alt-text.
    local caption_text = pandoc.utils.stringify(el.caption.long)
    if caption_text == "" then
        return el.content
    end
    return el
end

function Math(el)
    if el.mathtype == "InlineMath" then
        return pandoc.RawInline("markdown", "$" .. el.text .. "$")
    elseif el.mathtype == "DisplayMath" then
        return pandoc.RawInline("markdown", "\n$$\n" .. el.text .. "\n$$\n")
    end
end
