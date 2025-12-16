#!/usr/bin/env python3
"""
Obsidian Markdown → PreTeXt XML Converter

Converts Obsidian-flavored Markdown notes to PreTeXt XML sections.
Handles wikilinks, YAML frontmatter, MathJax equations, and generates
stable xml:id values.

Usage:
    python convert.py input_folder/ output_folder/
    python convert.py --single note.md output.ptx
    
Requirements:
    pip install pyyaml python-frontmatter
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

try:
    import frontmatter
except ImportError:
    print("Missing dependency. Install with: pip install python-frontmatter")
    sys.exit(1)


@dataclass
class NoteMetadata:
    """Parsed frontmatter from an Obsidian note."""
    title: str = ""
    tags: List[str] = field(default_factory=list)
    aliases: List[str] = field(default_factory=list)
    date: Optional[str] = None
    xml_id: str = ""
    source_file: str = ""


@dataclass
class ParsedNote:
    """A fully parsed Obsidian note."""
    metadata: NoteMetadata
    content: str
    outgoing_links: List[str] = field(default_factory=list)
    incoming_links: List[str] = field(default_factory=list)


class ObsidianToPreTeXt:
    """Converter from Obsidian Markdown to PreTeXt XML."""
    
    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.notes: Dict[str, ParsedNote] = {}
        self.link_map: Dict[str, str] = {}  # title/alias → xml_id
        self.backlinks: Dict[str, List[str]] = {}  # xml_id → list of linking xml_ids
    
    def generate_xml_id(self, title: str, filename: str) -> str:
        """
        Generate a stable xml:id from title and filename.
        
        Rules:
        1. Prefer title-based ID for readability
        2. Sanitize to valid XML NCName (letters, digits, hyphens, underscores)
        3. Use hash suffix for uniqueness if needed
        4. Prefix with 'sec-' for sections
        """
        base = title if title else Path(filename).stem
        
        sanitized = re.sub(r'[^a-zA-Z0-9\-_]', '-', base.lower())
        sanitized = re.sub(r'-+', '-', sanitized).strip('-')
        
        if not sanitized or not sanitized[0].isalpha():
            sanitized = 'sec-' + sanitized
        
        if sanitized in self.link_map.values():
            hash_suffix = hashlib.md5(filename.encode()).hexdigest()[:6]
            sanitized = f"{sanitized}-{hash_suffix}"
        
        return sanitized
    
    def parse_frontmatter(self, content: str, filename: str) -> Tuple[NoteMetadata, str]:
        """Extract YAML frontmatter and return metadata + remaining content."""
        post = frontmatter.loads(content)
        
        meta = NoteMetadata(
            title=post.get('title', Path(filename).stem),
            tags=post.get('tags', []),
            aliases=post.get('aliases', []),
            date=post.get('date', post.get('created', None)),
            source_file=filename
        )
        
        if isinstance(meta.tags, str):
            meta.tags = [t.strip() for t in meta.tags.split(',')]
        if isinstance(meta.aliases, str):
            meta.aliases = [a.strip() for a in meta.aliases.split(',')]
        
        meta.xml_id = self.generate_xml_id(meta.title, filename)
        
        return meta, post.content
    
    def extract_wikilinks(self, content: str) -> List[str]:
        """Extract all [[wikilinks]] from content."""
        pattern = r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]'
        return re.findall(pattern, content)
    
    def convert_wikilinks(self, content: str) -> str:
        """
        Convert [[wikilinks]] to PreTeXt <xref>.
        
        Patterns:
        - [[Note Title]] → <xref ref="xml-id"/>
        - [[Note Title|Display Text]] → <xref ref="xml-id" text="Display Text"/>
        - [[Note Title#Heading]] → <xref ref="xml-id"/> (heading anchors not supported)
        """
        def replace_link(match):
            full_match = match.group(0)
            inner = match.group(1)
            
            if '|' in inner:
                target, display = inner.split('|', 1)
            else:
                target, display = inner, None
            
            target = target.split('#')[0].strip()
            
            xml_id = self.link_map.get(target.lower())
            if not xml_id:
                for alias, xid in self.link_map.items():
                    if alias.lower() == target.lower():
                        xml_id = xid
                        break
            
            if xml_id:
                if display:
                    return f'<xref ref="{xml_id}" text="custom">{display}</xref>'
                else:
                    return f'<xref ref="{xml_id}"/>'
            else:
                return f'<em>{target}</em>'
        
        pattern = r'\[\[([^\]]+)\]\]'
        return re.sub(pattern, replace_link, content)
    
    def convert_math(self, content: str) -> str:
        """
        Convert MathJax notation to PreTeXt <m> and <me> tags.
        
        Patterns:
        - $inline$ → <m>inline</m>
        - $$display$$ → <me>display</me>
        - \[display\] → <me>display</me>
        - \(inline\) → <m>inline</m>
        """
        content = re.sub(
            r'\$\$(.+?)\$\$',
            r'<me>\1</me>',
            content,
            flags=re.DOTALL
        )
        
        content = re.sub(
            r'\\\[(.+?)\\\]',
            r'<me>\1</me>',
            content,
            flags=re.DOTALL
        )
        
        content = re.sub(
            r'\\\((.+?)\\\)',
            r'<m>\1</m>',
            content
        )
        
        content = re.sub(
            r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)',
            r'<m>\1</m>',
            content
        )
        
        return content
    
    def convert_markdown_blocks(self, content: str) -> str:
        """Convert Markdown block elements to PreTeXt."""
        
        lines = content.split('\n')
        result = []
        in_code_block = False
        in_list = False
        list_type = None
        code_lang = None
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            if line.startswith('```'):
                if not in_code_block:
                    code_lang = line[3:].strip() or 'text'
                    result.append(f'<program language="{code_lang}">')
                    result.append('<input>')
                    in_code_block = True
                else:
                    result.append('</input>')
                    result.append('</program>')
                    in_code_block = False
                i += 1
                continue
            
            if in_code_block:
                result.append(self.escape_xml(line))
                i += 1
                continue
            
            if line.startswith('> '):
                quote_lines = []
                while i < len(lines) and (lines[i].startswith('> ') or lines[i].strip() == ''):
                    if lines[i].startswith('> '):
                        quote_lines.append(lines[i][2:])
                    elif quote_lines:
                        quote_lines.append('')
                    i += 1
                result.append('<blockquote>')
                result.append('<p>' + ' '.join(quote_lines) + '</p>')
                result.append('</blockquote>')
                continue
            
            ul_match = re.match(r'^(\s*)[-*+]\s+(.+)$', line)
            ol_match = re.match(r'^(\s*)\d+\.\s+(.+)$', line)
            
            if ul_match or ol_match:
                if ul_match:
                    current_type = 'ul'
                    item_text = ul_match.group(2)
                else:
                    current_type = 'ol'
                    item_text = ol_match.group(2)
                
                if not in_list:
                    result.append(f'<{current_type}>')
                    in_list = True
                    list_type = current_type
                
                result.append(f'<li><p>{self.convert_inline(item_text)}</p></li>')
                i += 1
                continue
            elif in_list and line.strip() == '':
                result.append(f'</{list_type}>')
                in_list = False
                list_type = None
                i += 1
                continue
            elif in_list:
                result.append(f'</{list_type}>')
                in_list = False
                list_type = None
            
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if heading_match:
                level = len(heading_match.group(1))
                heading_text = heading_match.group(2)
                
                if level == 1:
                    result.append(f'<title>{self.escape_xml(heading_text)}</title>')
                elif level == 2:
                    result.append(f'<subsection><title>{self.escape_xml(heading_text)}</title>')
                else:
                    result.append(f'<paragraphs><title>{self.escape_xml(heading_text)}</title>')
                i += 1
                continue
            
            if line.strip():
                result.append(f'<p>{self.convert_inline(line)}</p>')
            
            i += 1
        
        if in_list:
            result.append(f'</{list_type}>')
        
        return '\n'.join(result)
    
    def convert_inline(self, text: str) -> str:
        """Convert inline Markdown to PreTeXt."""
        text = self.convert_wikilinks(text)
        text = self.convert_math(text)
        
        text = re.sub(r'\*\*(.+?)\*\*', r'<em>\1</em>', text)
        text = re.sub(r'__(.+?)__', r'<em>\1</em>', text)
        
        text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', text)
        text = re.sub(r'(?<!_)_(?!_)(.+?)(?<!_)_(?!_)', r'<em>\1</em>', text)
        
        text = re.sub(r'`([^`]+)`', r'<c>\1</c>', text)
        
        text = re.sub(
            r'\[([^\]]+)\]\(([^)]+)\)',
            r'<url href="\2">\1</url>',
            text
        )
        
        text = re.sub(r'~~(.+?)~~', r'<delete>\1</delete>', text)
        
        return text
    
    def escape_xml(self, text: str) -> str:
        """Escape special XML characters."""
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        return text
    
    def generate_pretext_section(self, note: ParsedNote) -> str:
        """Generate a complete PreTeXt <section> for a note."""
        meta = note.metadata
        
        tags_comment = ''
        if meta.tags:
            tags_comment = f'<!-- tags: {", ".join(meta.tags)} -->\n'
        
        backlinks_section = ''
        if note.incoming_links:
            backlinks_section = '\n<paragraphs>\n<title>Backlinks</title>\n<p>\n'
            for link_id in note.incoming_links:
                backlinks_section += f'<xref ref="{link_id}"/>\n'
            backlinks_section += '</p>\n</paragraphs>'
        
        content = self.convert_markdown_blocks(note.content)
        
        section = f'''<section xml:id="{meta.xml_id}">
{tags_comment}<title>{self.escape_xml(meta.title)}</title>

{content}
{backlinks_section}
</section>
'''
        return section
    
    def build_link_map(self):
        """Build mapping of titles/aliases to xml_ids."""
        for note in self.notes.values():
            meta = note.metadata
            self.link_map[meta.title.lower()] = meta.xml_id
            for alias in meta.aliases:
                self.link_map[alias.lower()] = meta.xml_id
    
    def compute_backlinks(self):
        """Compute incoming links for each note."""
        for source_id, note in self.notes.items():
            for link_target in note.outgoing_links:
                target_id = self.link_map.get(link_target.lower())
                if target_id and target_id in self.notes:
                    self.notes[target_id].incoming_links.append(note.metadata.xml_id)
    
    def process_vault(self) -> Dict[str, str]:
        """Process all .md files in the vault."""
        md_files = list(self.vault_path.glob('**/*.md'))
        
        for md_file in md_files:
            if md_file.name.startswith('.'):
                continue
            
            rel_path = md_file.relative_to(self.vault_path)
            content = md_file.read_text(encoding='utf-8')
            
            meta, body = self.parse_frontmatter(content, str(rel_path))
            outgoing = self.extract_wikilinks(body)
            
            self.notes[meta.xml_id] = ParsedNote(
                metadata=meta,
                content=body,
                outgoing_links=outgoing
            )
        
        self.build_link_map()
        self.compute_backlinks()
        
        results = {}
        for xml_id, note in self.notes.items():
            results[xml_id] = self.generate_pretext_section(note)
        
        return results
    
    def process_single_file(self, filepath: Path) -> str:
        """Process a single Markdown file."""
        content = filepath.read_text(encoding='utf-8')
        meta, body = self.parse_frontmatter(content, filepath.name)
        
        self.link_map[meta.title.lower()] = meta.xml_id
        for alias in meta.aliases:
            self.link_map[alias.lower()] = meta.xml_id
        
        note = ParsedNote(metadata=meta, content=body)
        return self.generate_pretext_section(note)
    
    def export_graph_data(self, output_path: Path):
        """Export notes-graph.json for the graph visualization."""
        graph_data = {
            "metadata": {
                "title": "Knowledge Graph",
                "generated": datetime.now().strftime("%Y-%m-%d"),
                "version": "1.0"
            },
            "categories": {
                "default": {"color": "#14b5ff", "label": "Notes"}
            },
            "nodes": [],
            "links": []
        }
        
        for xml_id, note in self.notes.items():
            graph_data["nodes"].append({
                "id": xml_id,
                "title": note.metadata.title,
                "group": "default",
                "url": f"{xml_id}.html",
                "tags": note.metadata.tags
            })
        
        seen_links = set()
        for xml_id, note in self.notes.items():
            for target_title in note.outgoing_links:
                target_id = self.link_map.get(target_title.lower())
                if target_id:
                    link_key = tuple(sorted([xml_id, target_id]))
                    if link_key not in seen_links:
                        graph_data["links"].append({
                            "source": xml_id,
                            "target": target_id
                        })
                        seen_links.add(link_key)
        
        output_path.write_text(json.dumps(graph_data, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description='Convert Obsidian Markdown to PreTeXt XML'
    )
    parser.add_argument('input', help='Input folder (vault) or single .md file')
    parser.add_argument('output', help='Output folder or single .ptx file')
    parser.add_argument('--single', action='store_true', help='Process single file')
    parser.add_argument('--graph', help='Export graph data to JSON file')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    output_path = Path(args.output)
    
    if args.single or input_path.is_file():
        converter = ObsidianToPreTeXt(input_path.parent)
        result = converter.process_single_file(input_path)
        output_path.write_text(result, encoding='utf-8')
        print(f"Converted: {input_path} → {output_path}")
    else:
        converter = ObsidianToPreTeXt(input_path)
        results = converter.process_vault()
        
        output_path.mkdir(parents=True, exist_ok=True)
        
        for xml_id, content in results.items():
            out_file = output_path / f"{xml_id}.ptx"
            out_file.write_text(content, encoding='utf-8')
            print(f"Converted: {xml_id}.ptx")
        
        if args.graph:
            graph_path = Path(args.graph)
            converter.export_graph_data(graph_path)
            print(f"Exported graph: {graph_path}")
        
        print(f"\nProcessed {len(results)} notes to {output_path}/")


if __name__ == '__main__':
    main()
