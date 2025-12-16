# Obsidian → PreTeXt Mapping Table

## Block Elements

| Obsidian Markdown | PreTeXt XML | Notes |
|-------------------|-------------|-------|
| `# Heading 1` | `<title>Heading 1</title>` | Top-level heading becomes section title |
| `## Heading 2` | `<subsection><title>...</title>` | Creates nested subsection |
| `### Heading 3+` | `<paragraphs><title>...</title>` | Lower headings use paragraphs |
| Paragraph text | `<p>text</p>` | Wrapped in paragraph tags |
| `> blockquote` | `<blockquote><p>...</p></blockquote>` | Quoted text |
| `- list item` | `<ul><li><p>...</p></li></ul>` | Unordered list |
| `1. list item` | `<ol><li><p>...</p></li></ol>` | Ordered list |
| ` ```lang ``` ` | `<program language="lang"><input>...</input></program>` | Code blocks |

## Inline Elements

| Obsidian Markdown | PreTeXt XML | Notes |
|-------------------|-------------|-------|
| `**bold**` | `<em>bold</em>` | PreTeXt uses `<em>` for emphasis |
| `*italic*` | `<em>italic</em>` | Same as bold in PreTeXt |
| `` `code` `` | `<c>code</c>` | Inline code |
| `[text](url)` | `<url href="url">text</url>` | External links |
| `[[Note Title]]` | `<xref ref="xml-id"/>` | Wikilinks become cross-references |
| `[[Note\|Display]]` | `<xref ref="xml-id" text="custom">Display</xref>` | Aliased wikilinks |
| `~~strikethrough~~` | `<delete>strikethrough</delete>` | Deleted text |

## Math Notation

| Obsidian/MathJax | PreTeXt XML | Notes |
|------------------|-------------|-------|
| `$inline$` | `<m>inline</m>` | Inline math |
| `$$display$$` | `<me>display</me>` | Display math (unnumbered) |
| `\(inline\)` | `<m>inline</m>` | Alternative inline syntax |
| `\[display\]` | `<me>display</me>` | Alternative display syntax |

## YAML Frontmatter

| Frontmatter Key | PreTeXt Usage | Notes |
|-----------------|---------------|-------|
| `title:` | `<title>` | Section title |
| `tags:` | XML comment | Preserved as `<!-- tags: a, b, c -->` |
| `aliases:` | Link resolution | Used to resolve wikilinks |
| `date:` | Not used | Could be added to metadata |

## XML ID Generation Rules

1. **Source**: Prefer `title` from frontmatter, fallback to filename stem
2. **Sanitization**: 
   - Convert to lowercase
   - Replace non-alphanumeric characters with hyphens
   - Collapse multiple hyphens
   - Remove leading/trailing hyphens
3. **Prefix**: Add `sec-` if ID doesn't start with a letter
4. **Uniqueness**: Append 6-character MD5 hash suffix if collision detected

### Examples

| Title | Filename | Generated xml:id |
|-------|----------|------------------|
| Introduction to Topology | `intro-topology.md` | `introduction-to-topology` |
| 2.1 Metric Spaces | `2.1-metric.md` | `sec-2-1-metric-spaces` |
| (duplicate) | `metric2.md` | `sec-2-1-metric-spaces-a1b2c3` |

## Backlink Strategy

1. **Collection Phase**: During vault processing, extract all `[[wikilinks]]`
2. **Resolution**: Map each link target to its `xml:id` using title/alias lookup
3. **Reverse Index**: Build map of `target_id → [source_ids]`
4. **Injection**: Append `<paragraphs>` section with backlinks to each note

### Example Output

```xml
<paragraphs>
<title>Backlinks</title>
<p>
<xref ref="continuous-functions"/>
<xref ref="metric-spaces"/>
</p>
</paragraphs>
```

## File Structure

### Input (Obsidian Vault)
```
vault/
├── Introduction to Topology.md
├── Metric Spaces.md
├── Continuous Functions.md
└── subfolder/
    └── Convergence.md
```

### Output (PreTeXt Sections)
```
output/
├── introduction-to-topology.ptx
├── metric-spaces.ptx
├── continuous-functions.ptx
├── convergence.ptx
└── notes-graph.json (optional)
```

## Usage Examples

### Convert entire vault
```bash
python convert.py ~/obsidian-vault/ ./pretext-sections/
```

### Convert with graph export
```bash
python convert.py ~/obsidian-vault/ ./pretext-sections/ --graph notes-graph.json
```

### Convert single file
```bash
python convert.py --single note.md output.ptx
```

### Using with Pandoc (alternative)

For simple conversions without wikilinks:

```bash
pandoc input.md -f markdown -t html -o temp.html
# Then manually wrap in PreTeXt structure
```

The Python script is preferred for full Obsidian compatibility.
