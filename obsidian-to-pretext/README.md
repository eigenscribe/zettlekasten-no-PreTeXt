# Obsidian → PreTeXt Converter

Convert your Obsidian Markdown notes to PreTeXt XML sections.

## Features

- **Wikilinks** → `<xref>` cross-references
- **YAML frontmatter** → titles, tags, aliases
- **MathJax** → `<m>` and `<me>` tags
- **Backlinks** → automatically computed and injected
- **Graph export** → JSON for knowledge graph visualization

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Convert entire vault

```bash
python convert.py ~/my-vault/ ./output/
```

### Convert with graph data

```bash
python convert.py ~/my-vault/ ./output/ --graph notes-graph.json
```

### Convert single file

```bash
python convert.py --single note.md output.ptx
```

## Example

**Input:** `sample-note.md`
```markdown
---
title: Introduction to Topology
tags: [topology, math]
---

A **topological space** is defined as $X, \tau$.

See [[Metric Spaces]] for examples.
```

**Output:** `introduction-to-topology.ptx`
```xml
<section xml:id="introduction-to-topology">
<!-- tags: topology, math -->
<title>Introduction to Topology</title>

<p>A <em>topological space</em> is defined as <m>X, \tau</m>.</p>

<p>See <xref ref="metric-spaces"/> for examples.</p>

</section>
```

## Documentation

See `MAPPING.md` for the complete conversion reference.

## XML ID Rules

1. Based on title (or filename if no title)
2. Lowercased, special chars → hyphens
3. Prefixed with `sec-` if starts with number
4. Hash suffix added for duplicates

## Backlink Strategy

The converter:
1. Extracts all `[[wikilinks]]` from each note
2. Builds a reverse index of incoming links
3. Appends a "Backlinks" section to each note with `<xref>` elements

## PreTeXt Integration

Copy output `.ptx` files to your PreTeXt `source/` directory and include them:

```xml
<chapter xml:id="notes">
  <title>My Notes</title>
  <xi:include href="introduction-to-topology.ptx"/>
  <xi:include href="metric-spaces.ptx"/>
</chapter>
```
