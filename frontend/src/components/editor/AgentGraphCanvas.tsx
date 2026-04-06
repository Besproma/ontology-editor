'use client';

import { memo, useEffect, useMemo, useRef } from 'react';
import { Maximize2 } from 'lucide-react';
import { DataSet } from 'vis-data';
import { Network } from 'vis-network';
import 'vis-network/styles/vis-network.css';

type GraphEntity = {
  id: string;
  name?: string;
  description?: string;
  type?: string;
  entity_category?: string;
  node_kind?: string;
  instance_label?: string;
};

type GraphRelation = {
  from_id: string;
  from_name?: string;
  relation: string;
  to_id: string;
  to_name?: string;
};

type AgentGraphCanvasProps = {
  entities: GraphEntity[];
  relations: GraphRelation[];
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string | null) => void;
};

const DYNAMIC_LAYOUT_NODE_LIMIT = 10;
const DYNAMIC_LAYOUT_EDGE_LIMIT = 12;

function syncNodes(dataSet: DataSet<VisNode>, nextNodes: VisNode[]) {
  const currentIds = new Set(dataSet.getIds() as string[]);
  const nextIds = new Set(nextNodes.map((node) => node.id));

  const toAdd: VisNode[] = [];
  const toUpdate: VisNode[] = [];
  const toRemove: string[] = [];

  nextNodes.forEach((node) => {
    if (!currentIds.has(node.id)) {
      toAdd.push(node);
      return;
    }

    const existing = dataSet.get(node.id);
    if (!existing) {
      toAdd.push(node);
      return;
    }

    if (
      existing.label !== node.label ||
      existing.title !== node.title ||
      JSON.stringify(existing.color) !== JSON.stringify(node.color)
    ) {
      toUpdate.push(node);
    }
  });

  currentIds.forEach((id) => {
    if (!nextIds.has(id)) {
      toRemove.push(id);
    }
  });

  if (toAdd.length > 0) {
    dataSet.add(toAdd);
  }
  if (toUpdate.length > 0) {
    dataSet.update(toUpdate);
  }
  if (toRemove.length > 0) {
    dataSet.remove(toRemove);
  }
}

function syncEdges(dataSet: DataSet<VisEdge>, nextEdges: VisEdge[]) {
  const currentIds = new Set(dataSet.getIds() as string[]);
  const nextIds = new Set(nextEdges.map((edge) => edge.id));

  const toAdd: VisEdge[] = [];
  const toUpdate: VisEdge[] = [];
  const toRemove: string[] = [];

  nextEdges.forEach((edge) => {
    if (!currentIds.has(edge.id)) {
      toAdd.push(edge);
      return;
    }

    const existing = dataSet.get(edge.id);
    if (!existing) {
      toAdd.push(edge);
      return;
    }

    if (
      existing.from !== edge.from ||
      existing.to !== edge.to ||
      existing.label !== edge.label
    ) {
      toUpdate.push(edge);
    }
  });

  currentIds.forEach((id) => {
    if (!nextIds.has(id)) {
      toRemove.push(id);
    }
  });

  if (toAdd.length > 0) {
    dataSet.add(toAdd);
  }
  if (toUpdate.length > 0) {
    dataSet.update(toUpdate);
  }
  if (toRemove.length > 0) {
    dataSet.remove(toRemove);
  }
}

type VisNode = {
  id: string;
  label: string;
  title?: string;
  shape: 'box';
  margin: { top: number; right: number; bottom: number; left: number };
  shapeProperties: { borderRadius: number };
  borderWidth: number;
  color: {
    background: string;
    border: string;
    highlight: {
      background: string;
      border: string;
    };
  };
  font: {
    color: string;
    size: number;
    face: string;
    multi: boolean;
    bold: {
      color: string;
    };
  };
  shadow: {
    enabled: boolean;
    color: string;
    size: number;
    x: number;
    y: number;
  };
};

type VisEdge = {
  id: string;
  from: string;
  to: string;
  label: string;
  arrows: 'to';
  width: number;
  color: {
    color: string;
    highlight: string;
    hover: string;
  };
  font: {
    size: number;
    color: string;
    strokeWidth: number;
    strokeColor: string;
    align: 'horizontal';
  };
  smooth: {
    enabled: boolean;
    type: 'continuous';
    roundness: number;
  };
};

function getNodePalette(type?: string, category?: string, nodeKind?: string) {
  if (nodeKind === 'instance') {
    return {
      background: '#e2e8f0',
      border: '#334155',
      highlight: { background: '#cbd5e1', border: '#0f172a' },
    };
  }

  const normalized = `${type || ''} ${category || ''}`.toLowerCase();
  if (normalized.includes('document') || normalized.includes('单据') || normalized.includes('订单')) {
    return { background: '#dbeafe', border: '#3b82f6', highlight: { background: '#bfdbfe', border: '#2563eb' } };
  }
  if (normalized.includes('participant') || normalized.includes('供应商') || normalized.includes('组织')) {
    return { background: '#d1fae5', border: '#10b981', highlight: { background: '#a7f3d0', border: '#059669' } };
  }
  if (normalized.includes('event') || normalized.includes('流程') || normalized.includes('审批')) {
    return { background: '#f3e8ff', border: '#a855f7', highlight: { background: '#e9d5ff', border: '#9333ea' } };
  }
  return { background: '#fef3c7', border: '#f59e0b', highlight: { background: '#fde68a', border: '#d97706' } };
}

export const AgentGraphCanvas = memo(function AgentGraphCanvas({
  entities,
  relations,
  selectedNodeId,
  onSelectNode,
}: AgentGraphCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const networkRef = useRef<Network | null>(null);
  const nodesRef = useRef(new DataSet<VisNode>([]));
  const edgesRef = useRef(new DataSet<VisEdge>([]));
  const onSelectNodeRef = useRef(onSelectNode);
  const lastGraphSignatureRef = useRef('');

  useEffect(() => {
    onSelectNodeRef.current = onSelectNode;
  }, [onSelectNode]);

  const entityIds = useMemo(() => new Set(entities.map((entity) => entity.id)), [entities]);

  const canvasNodes = useMemo<VisNode[]>(
    () =>
      entities.map((entity) => {
        const palette = getNodePalette(entity.type, entity.instance_label || entity.entity_category, entity.node_kind);
        const titleParts = [
          entity.name || entity.id,
          entity.instance_label || entity.entity_category || entity.type,
          entity.description,
        ]
          .filter(Boolean)
          .join('\n');
        return {
          id: entity.id,
          label: [entity.name || entity.id, entity.instance_label || entity.entity_category || entity.type || '未分类'].join('\n'),
          title: titleParts,
          shape: 'box',
          margin: { top: 12, right: 20, bottom: 12, left: 20 },
          shapeProperties: { borderRadius: 24 },
          borderWidth: 2,
          color: palette,
          font: {
            color: '#0f172a',
            size: 15,
            face: 'system-ui, -apple-system, sans-serif',
            multi: true,
            bold: { color: '#0f172a' },
          },
          shadow: {
            enabled: true,
            color: 'rgba(15, 23, 42, 0.08)',
            size: 12,
            x: 0,
            y: 4,
          },
        };
      }),
    [entities]
  );

  const canvasEdges = useMemo<VisEdge[]>(
    () =>
      relations
        .filter((relation) => entityIds.has(relation.from_id) && entityIds.has(relation.to_id))
        .map((relation, index) => ({
          id: `${relation.from_id}-${relation.to_id}-${relation.relation}-${index}`,
          from: relation.from_id,
          to: relation.to_id,
          label: relation.relation,
          arrows: 'to',
          width: 2,
          color: {
            color: '#94a3b8',
            highlight: '#2563eb',
            hover: '#64748b',
          },
          font: {
            size: 12,
            color: '#475569',
            strokeWidth: 3,
            strokeColor: '#ffffff',
            align: 'horizontal',
          },
          smooth: {
            enabled: true,
            type: 'continuous',
            roundness: 0.45,
          },
        })),
    [entityIds, relations]
  );

  const graphSignature = useMemo(
    () =>
      JSON.stringify({
        nodes: canvasNodes.map((node) => node.id),
        edges: canvasEdges.map((edge) => edge.id),
      }),
    [canvasEdges, canvasNodes]
  );

  useEffect(() => {
    if (!containerRef.current || networkRef.current) {
      return;
    }

    const network = new Network(
      containerRef.current,
      {
        nodes: nodesRef.current,
        edges: edgesRef.current,
      },
      {
        layout: {
          improvedLayout: false,
        },
        interaction: {
          hover: true,
          tooltipDelay: 200,
          zoomView: true,
          dragView: true,
          hideEdgesOnDrag: true,
        },
        physics: {
          enabled: false,
          solver: 'forceAtlas2Based',
          forceAtlas2Based: {
            gravitationalConstant: -52,
            centralGravity: 0.01,
            springLength: 145,
            springConstant: 0.08,
            damping: 0.68,
            avoidOverlap: 0.18,
          },
          stabilization: {
            enabled: true,
            iterations: 40,
            updateInterval: 50,
          },
        },
      }
    );

    network.on('click', (params: { nodes: string[] }) => {
      if (params.nodes.length > 0) {
        onSelectNodeRef.current(params.nodes[0]);
        return;
      }
      onSelectNodeRef.current(null);
    });

    networkRef.current = network;
    return () => {
      network.destroy();
      networkRef.current = null;
    };
  }, []);

  useEffect(() => {
    syncNodes(nodesRef.current, canvasNodes);
    syncEdges(edgesRef.current, canvasEdges);

    if (networkRef.current) {
      const isGraphChanged = graphSignature !== lastGraphSignatureRef.current;
      const shouldUsePhysics =
        canvasNodes.length <= DYNAMIC_LAYOUT_NODE_LIMIT &&
        canvasEdges.length <= DYNAMIC_LAYOUT_EDGE_LIMIT;

      networkRef.current.setOptions({
        physics: shouldUsePhysics
          ? {
              enabled: true,
              solver: 'forceAtlas2Based',
              forceAtlas2Based: {
                gravitationalConstant: -52,
                centralGravity: 0.01,
                springLength: 145,
                springConstant: 0.08,
                damping: 0.68,
                avoidOverlap: 0.18,
              },
              stabilization: {
                enabled: true,
                iterations: 40,
                updateInterval: 50,
              },
            }
          : {
              enabled: false,
            },
      });

      if (shouldUsePhysics && isGraphChanged) {
        networkRef.current.stabilize(40);
        networkRef.current.stopSimulation();
        networkRef.current.setOptions({ physics: { enabled: false } });
      }

      if (isGraphChanged) {
        networkRef.current.fit({
          animation: {
            duration: 280,
            easingFunction: 'easeOutCubic',
          },
        });
      }
    }
    lastGraphSignatureRef.current = graphSignature;
  }, [canvasNodes, canvasEdges, graphSignature]);

  useEffect(() => {
    if (!networkRef.current || !selectedNodeId || !entityIds.has(selectedNodeId)) {
      return;
    }
    networkRef.current.selectNodes([selectedNodeId]);
    networkRef.current.focus(selectedNodeId, {
      scale: 1.03,
      animation: {
        duration: 220,
        easingFunction: 'easeInOutQuad',
      },
    });
  }, [entityIds, selectedNodeId]);

  return (
    <div className="relative h-[340px] overflow-hidden rounded-[24px] border border-slate-200 bg-[radial-gradient(circle_at_top,_rgba(191,219,254,0.38),_transparent_32%),linear-gradient(180deg,_rgba(248,250,252,0.98)_0%,_rgba(241,245,249,0.92)_100%)]">
      <style jsx global>{`
        .vis-manipulation,
        .vis-edit-mode,
        .vis-close {
          display: none !important;
        }
      `}</style>
      <div ref={containerRef} className="h-full w-full" />
      <button
        type="button"
        onClick={() => {
          networkRef.current?.fit({
            animation: {
              duration: 260,
              easingFunction: 'easeInOutQuad',
            },
          });
        }}
        className="absolute bottom-4 right-4 rounded-xl border border-slate-200 bg-white/92 p-2.5 text-slate-600 shadow-sm transition-colors hover:bg-white hover:text-blue-600"
        title="自动适应图谱"
      >
        <Maximize2 className="h-4 w-4" />
      </button>
    </div>
  );
});
