/**
 * Zettelkasten Knowledge Graph - Standalone D3.js Module
 * 
 * Pure ES module for rendering an interactive force-directed graph.
 * No React, no build tools required.
 * 
 * Usage:
 *   import { initGraph } from './graph.js';
 *   initGraph('notes-graph.json', '#graph-svg');
 */

const DEFAULT_CONFIG = {
  nodeRadius: 8,
  nodeRadiusScale: 4,
  linkDistance: 120,
  chargeStrength: -400,
  fontSize: 11,
  fontFamily: 'Aclonica, sans-serif',
  linkColor: 'rgba(20, 181, 255, 0.35)',
  linkWidth: 2,
  glowBlur: 8,
  animationDuration: 300
};

let simulation = null;
let svg = null;
let graphData = null;
let categories = {};
let config = { ...DEFAULT_CONFIG };

/**
 * Initialize the knowledge graph
 * @param {string} dataUrl - Path to notes-graph.json
 * @param {string} svgSelector - CSS selector for SVG element
 * @param {Object} options - Optional configuration overrides
 */
export async function initGraph(dataUrl, svgSelector, options = {}) {
  config = { ...DEFAULT_CONFIG, ...options };
  
  try {
    const response = await fetch(dataUrl);
    if (!response.ok) throw new Error(`Failed to load graph data: ${response.status}`);
    
    const data = await response.json();
    graphData = processGraphData(data);
    categories = data.categories || {};
    
    renderGraph(svgSelector);
    buildLegend();
    setupTooltip();
    setupControls();
    
  } catch (error) {
    console.error('Graph initialization failed:', error);
    document.querySelector(svgSelector)?.insertAdjacentHTML('afterend', 
      `<p style="color: #f78166; text-align: center; padding: 2rem;">Failed to load graph: ${error.message}</p>`
    );
  }
}

/**
 * Process raw JSON into D3-compatible format
 */
function processGraphData(data) {
  const nodeMap = new Map();
  
  const nodes = data.nodes.map(node => {
    const linkCount = data.links.filter(l => 
      l.source === node.id || l.target === node.id
    ).length;
    
    const processedNode = {
      id: node.id,
      title: node.title,
      group: node.group || 'prototypes',
      url: node.url || `#${node.id}`,
      tags: node.tags || [],
      val: linkCount + 1
    };
    
    nodeMap.set(node.id, processedNode);
    return processedNode;
  });
  
  const links = data.links
    .filter(link => nodeMap.has(link.source) && nodeMap.has(link.target))
    .map(link => ({
      source: link.source,
      target: link.target
    }));
  
  return { nodes, links };
}

/**
 * Render the D3 force-directed graph
 */
function renderGraph(svgSelector) {
  const container = document.querySelector(svgSelector);
  if (!container) {
    console.error('Graph container not found:', svgSelector);
    return;
  }
  
  const width = container.clientWidth || 800;
  const height = container.clientHeight || 600;
  
  d3.select(svgSelector).selectAll('*').remove();
  
  svg = d3.select(svgSelector)
    .attr('viewBox', [0, 0, width, height])
    .attr('preserveAspectRatio', 'xMidYMid meet');
  
  const defs = svg.append('defs');
  Object.entries(categories).forEach(([key, cat]) => {
    const filter = defs.append('filter')
      .attr('id', `glow-${key}`)
      .attr('x', '-50%')
      .attr('y', '-50%')
      .attr('width', '200%')
      .attr('height', '200%');
    
    filter.append('feGaussianBlur')
      .attr('stdDeviation', config.glowBlur)
      .attr('result', 'coloredBlur');
    
    const merge = filter.append('feMerge');
    merge.append('feMergeNode').attr('in', 'coloredBlur');
    merge.append('feMergeNode').attr('in', 'SourceGraphic');
  });
  
  simulation = d3.forceSimulation(graphData.nodes)
    .force('link', d3.forceLink(graphData.links)
      .id(d => d.id)
      .distance(config.linkDistance))
    .force('charge', d3.forceManyBody().strength(config.chargeStrength))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collision', d3.forceCollide().radius(d => getNodeRadius(d) + 10));
  
  const link = svg.append('g')
    .attr('class', 'links')
    .selectAll('line')
    .data(graphData.links)
    .join('line')
    .attr('stroke', config.linkColor)
    .attr('stroke-width', config.linkWidth)
    .attr('stroke-opacity', 0.6);
  
  const nodeGroup = svg.append('g')
    .attr('class', 'nodes')
    .selectAll('g')
    .data(graphData.nodes)
    .join('g')
    .attr('class', 'node')
    .style('cursor', 'pointer')
    .call(drag(simulation));
  
  nodeGroup.append('circle')
    .attr('r', d => getNodeRadius(d))
    .attr('fill', d => getNodeColor(d))
    .attr('stroke', 'rgba(255, 255, 255, 0.3)')
    .attr('stroke-width', 1.5)
    .attr('filter', d => `url(#glow-${d.group})`);
  
  nodeGroup.append('text')
    .text(d => d.title)
    .attr('dy', d => getNodeRadius(d) + 14)
    .attr('text-anchor', 'middle')
    .attr('fill', 'rgba(255, 255, 255, 0.9)')
    .attr('font-family', config.fontFamily)
    .attr('font-size', config.fontSize)
    .attr('pointer-events', 'none');
  
  nodeGroup
    .on('click', handleNodeClick)
    .on('mouseenter', handleNodeHover)
    .on('mouseleave', handleNodeLeave);
  
  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y);
    
    nodeGroup.attr('transform', d => `translate(${d.x},${d.y})`);
  });
  
  simulation.on('end', () => {
    zoomToFit();
  });
  
  const zoom = d3.zoom()
    .scaleExtent([0.2, 4])
    .on('zoom', (event) => {
      svg.selectAll('.links, .nodes').attr('transform', event.transform);
    });
  
  svg.call(zoom);
  
  window.graphZoom = zoom;
  window.graphSvg = svg;
}

/**
 * Get node radius based on connection count
 */
function getNodeRadius(node) {
  return config.nodeRadius + Math.sqrt(node.val) * config.nodeRadiusScale;
}

/**
 * Get node color from category
 */
function getNodeColor(node) {
  return categories[node.group]?.color || '#14b5ff';
}

/**
 * Create drag behavior
 */
function drag(simulation) {
  function dragstarted(event) {
    if (!event.active) simulation.alphaTarget(0.3).restart();
    event.subject.fx = event.subject.x;
    event.subject.fy = event.subject.y;
  }
  
  function dragged(event) {
    event.subject.fx = event.x;
    event.subject.fy = event.y;
  }
  
  function dragended(event) {
    if (!event.active) simulation.alphaTarget(0);
    event.subject.fx = null;
    event.subject.fy = null;
  }
  
  return d3.drag()
    .on('start', dragstarted)
    .on('drag', dragged)
    .on('end', dragended);
}

/**
 * Handle node click - navigate to note
 */
function handleNodeClick(event, d) {
  event.preventDefault();
  if (d.url) {
    window.location.href = d.url;
  }
}

/**
 * Handle node hover - show tooltip
 */
function handleNodeHover(event, d) {
  const tooltip = document.getElementById('node-tooltip');
  if (!tooltip) return;
  
  const titleEl = tooltip.querySelector('.tooltip-title');
  const tagsEl = tooltip.querySelector('.tooltip-tags');
  
  if (titleEl) titleEl.textContent = d.title;
  if (tagsEl) {
    tagsEl.innerHTML = d.tags.map(tag => 
      `<span class="tooltip-tag">${tag}</span>`
    ).join('');
  }
  
  const rect = event.target.getBoundingClientRect();
  const containerRect = document.querySelector('.graph-canvas-container').getBoundingClientRect();
  
  tooltip.style.left = `${rect.left - containerRect.left + 20}px`;
  tooltip.style.top = `${rect.top - containerRect.top - 10}px`;
  tooltip.classList.add('visible');
  
  d3.select(event.target)
    .transition()
    .duration(150)
    .attr('r', getNodeRadius(d) * 1.3);
}

/**
 * Handle node leave - hide tooltip
 */
function handleNodeLeave(event, d) {
  const tooltip = document.getElementById('node-tooltip');
  if (tooltip) tooltip.classList.remove('visible');
  
  d3.select(event.target)
    .transition()
    .duration(150)
    .attr('r', getNodeRadius(d));
}

/**
 * Build the category legend
 */
function buildLegend() {
  const legendContainer = document.getElementById('graph-legend-items');
  if (!legendContainer) return;
  
  legendContainer.innerHTML = Object.entries(categories).map(([key, cat]) => `
    <div class="legend-item">
      <span class="legend-color" style="background-color: ${cat.color}; color: ${cat.color};"></span>
      <span>${cat.label}</span>
    </div>
  `).join('');
}

/**
 * Setup tooltip element
 */
function setupTooltip() {
  const container = document.querySelector('.graph-canvas-container');
  if (!container || document.getElementById('node-tooltip')) return;
  
  container.insertAdjacentHTML('beforeend', `
    <div id="node-tooltip" class="node-tooltip">
      <div class="tooltip-title"></div>
      <div class="tooltip-tags"></div>
    </div>
  `);
}

/**
 * Setup zoom controls
 */
function setupControls() {
  const container = document.querySelector('.graph-canvas-container');
  if (!container || document.querySelector('.graph-controls')) return;
  
  container.insertAdjacentHTML('beforeend', `
    <div class="graph-controls">
      <button class="control-btn" id="zoom-in" title="Zoom In">+</button>
      <button class="control-btn" id="zoom-out" title="Zoom Out">−</button>
      <button class="control-btn" id="zoom-fit" title="Fit to View">⊡</button>
    </div>
  `);
  
  document.getElementById('zoom-in')?.addEventListener('click', () => {
    window.graphSvg?.transition().call(window.graphZoom.scaleBy, 1.3);
  });
  
  document.getElementById('zoom-out')?.addEventListener('click', () => {
    window.graphSvg?.transition().call(window.graphZoom.scaleBy, 0.7);
  });
  
  document.getElementById('zoom-fit')?.addEventListener('click', zoomToFit);
}

/**
 * Zoom to fit all nodes in view
 */
function zoomToFit() {
  if (!svg || !graphData?.nodes.length) return;
  
  const bounds = {
    minX: Math.min(...graphData.nodes.map(n => n.x || 0)),
    maxX: Math.max(...graphData.nodes.map(n => n.x || 0)),
    minY: Math.min(...graphData.nodes.map(n => n.y || 0)),
    maxY: Math.max(...graphData.nodes.map(n => n.y || 0))
  };
  
  const padding = 60;
  const width = svg.attr('viewBox').split(' ')[2];
  const height = svg.attr('viewBox').split(' ')[3];
  
  const dx = bounds.maxX - bounds.minX + padding * 2;
  const dy = bounds.maxY - bounds.minY + padding * 2;
  const x = (bounds.minX + bounds.maxX) / 2;
  const y = (bounds.minY + bounds.maxY) / 2;
  const scale = Math.min(0.9 / Math.max(dx / width, dy / height), 2);
  
  const transform = d3.zoomIdentity
    .translate(width / 2, height / 2)
    .scale(scale)
    .translate(-x, -y);
  
  svg.transition()
    .duration(config.animationDuration)
    .call(window.graphZoom.transform, transform);
}

/**
 * Re-render graph on window resize
 */
let resizeTimeout;
window.addEventListener('resize', () => {
  clearTimeout(resizeTimeout);
  resizeTimeout = setTimeout(() => {
    if (graphData) {
      const svgEl = document.querySelector('#graph-svg');
      if (svgEl) {
        const container = svgEl.parentElement;
        svgEl.setAttribute('viewBox', `0 0 ${container.clientWidth} ${container.clientHeight}`);
      }
    }
  }, 250);
});

export { zoomToFit, simulation };
