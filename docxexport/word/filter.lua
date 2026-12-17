-- Maps the marker <div>s emitted by docxexport/macros.py and tables.py onto Word styles / raw OpenXML.
-- Runs inside Pandoc (--lua-filter).
local styles = {
  tabletitle   = 'Table Caption',
  ReportNote   = 'Callout Note',
  center       = 'Centered',
  AlignCenter  = 'Cell Center',
  AlignRight   = 'Cell Right',
  CoverCompany = 'Cover Company',
  CoverTitle   = 'Cover Title',
  CoverId      = 'Cover Id',
  CoverHeading = 'Cover Heading',
  CoverPurpose = 'Cover Purpose',
}

local PAGE_BREAK = '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'

-- Table of contents as a Word field; the export step updates it when Word is installed,
-- otherwise Word offers to update fields when the file is opened.
local TOC = [[
<w:sdt>
  <w:sdtPr><w:docPartObj><w:docPartGallery w:val="Table of Contents"/><w:docPartUnique/></w:docPartObj></w:sdtPr>
  <w:sdtContent>
    <w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>Contents</w:t></w:r></w:p>
    <w:p>
      <w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>
      <w:r><w:instrText xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText></w:r>
      <w:r><w:fldChar w:fldCharType="separate"/></w:r>
      <w:r><w:t>Right-click here and choose Update Field to build the table of contents.</w:t></w:r>
      <w:r><w:fldChar w:fldCharType="end"/></w:r>
    </w:p>
  </w:sdtContent>
</w:sdt>
]]

function Div(el)
  local cls = el.classes[1]
  if cls == 'pagebreak' then
    return pandoc.RawBlock('openxml', PAGE_BREAK)
  elseif cls == 'toc' then
    return pandoc.RawBlock('openxml', TOC)
  elseif cls and styles[cls] then
    el.attributes['custom-style'] = styles[cls]
    return el
  end
end

-- \TodoAnchor produces a paragraph holding only an empty, labelled span. Move that
-- bookmark into the next paragraph/heading so no blank paragraph is left in Word.
local function is_anchor_para(b)
  return b.t == 'Para' and #b.content == 1 and b.content[1].t == 'Span'
    and #b.content[1].content == 0 and b.content[1].identifier ~= ''
end

function Blocks(blocks)
  local out, pending = pandoc.List(), nil
  for _, b in ipairs(blocks) do
    if is_anchor_para(b) then
      if pending then out:insert(pandoc.Para({ pending })) end
      pending = b.content[1]
    else
      if pending then
        if b.t == 'Para' or b.t == 'Plain' or b.t == 'Header' then
          b.content:insert(1, pending)
          if b.content[2] and (b.content[2].t == 'Space' or b.content[2].t == 'SoftBreak') then
            b.content:remove(2)
          end
        else
          out:insert(pandoc.Para({ pending }))
        end
        pending = nil
      end
      out:insert(b)
    end
  end
  if pending then out:insert(pandoc.Para({ pending })) end
  return out
end
