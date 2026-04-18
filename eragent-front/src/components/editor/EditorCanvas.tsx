import { useEffect, useRef, useCallback, useState, type DragEvent } from 'react';
import { Network } from 'vis-network';
import { DataSet } from 'vis-data';
import { Blocks, Orbit, ScanSearch, Undo2 } from 'lucide-react';
import 'vis-network/styles/vis-network.css';

import { useEditorStore, type EntityNodeType, type EntityNodeData, type EdgeData } from '@/store/editorStore';
import { PROPERTY_NODE_COLOR, resolveNodeColor, resolveTemplateNodeColor } from '@/lib/editor-node-color';

let idCounter = 100;
// 生成唯一的节点和边 ID
const getId = () => `node-${idCounter++}`;
const getEdgeId = () => `edge-${idCounter++}`;
const LAYOUT_ANIMATION_DURATION = 520;

const easeOutBack = (progress: number) => {
  const overshoot = 1.70158;
  const curve = overshoot + 1;
  return 1 + curve * Math.pow(progress - 1, 3) + overshoot * Math.pow(progress - 1, 2);
};

const getFontColor = () => {
  return '#1e293b'; 
};

type CanvasPoint = {
  x: number;
  y: number;
};

export function EditorCanvas() {
  const containerRef = useRef<HTMLDivElement>(null);
  const networkRef = useRef<Network | null>(null);
  const connectDotRef = useRef<HTMLDivElement>(null);
  const layoutAnimationFrameRef = useRef<number | null>(null);
  const layoutRestoreSnapshotRef = useRef<Record<string, CanvasPoint> | null>(null);
  const arrangedInteractionModeRef = useRef(false);
  // 用于记录拖拽连线时的临时状态
  const drawingEdgeRef = useRef<{from: string | null, toX: number, toY: number}>({from: null, toX: 0, toY: 0});
  const [canRestoreLayout, setCanRestoreLayout] = useState(false);
  
  const { 
    categories,
    nodes, 
    edges, 
    addNode,
    addNodes,
    addEdges,
    updateNodeData,
    setSelectedNodeId,
    setSelectedEdgeId,
    setNodes,
    setEdges,
    addEdge
  } = useEditorStore();

  // 使用 vis-data 的 DataSet 管理数据，这是 vis-network 性能的核心
  const nodesDataSet = useRef(new DataSet(nodes));
  const edgesDataSet = useRef(new DataSet(edges));

  const syncNodePositionsToStore = useCallback((nodeIds: string[]) => {
    if (!networkRef.current || nodeIds.length === 0) {
      return;
    }

    const positions = networkRef.current.getPositions(nodeIds);
    const nodeIdSet = new Set(nodeIds);
    const state = useEditorStore.getState();

    setNodes(
      state.nodes.map((node) => {
        if (!nodeIdSet.has(node.id)) {
          return node;
        }

        const nextPosition = positions[node.id];
        if (!nextPosition) {
          return node;
        }

        return {
          ...node,
          x: nextPosition.x,
          y: nextPosition.y,
        };
      })
    );
  }, [setNodes]);

  const setInteractivePhysicsEnabled = useCallback((enabled: boolean) => {
    if (!networkRef.current) {
      return;
    }

    if (enabled && nodesDataSet.current.length > 500) {
      return;
    }

    networkRef.current.setOptions({
      physics: {
        enabled,
        stabilization: {
          enabled: false,
        },
      },
    });
    if (enabled) {
      networkRef.current.startSimulation();
    } else {
      networkRef.current.stopSimulation();
    }
  }, []);

  // 【性能优化核心】同步 Zustand store 和 vis-network DataSet
  // 针对 10000 节点级别的图谱，必须避免在循环中使用 O(N) 的 .includes()，并使用批量更新 (Batch Updates)
  useEffect(() => {
    // 1. 将现有的 ID 转换为 Set，提供 O(1) 的查询复杂度
    const currentIdsSet = new Set(nodesDataSet.current.getIds() as (string | number)[]);
    const storeNodeIdsSet = new Set(nodes.map(n => n.id));
    
    // 用于批量操作的数组
    const nodesToAdd: EntityNodeData[] = [];
    const nodesToUpdate: EntityNodeData[] = [];
    const nodesToRemove: (string | number)[] = [];

    // 2. 对比新增和更新
    nodes.forEach(node => {
      const resolvedColor = resolveNodeColor(node.type, categories, node.color);

      if (!currentIdsSet.has(node.id)) {
        nodesToAdd.push({
          ...node,
          color: resolvedColor,
        });
      } else {
        const existing = nodesDataSet.current.get(node.id) as EntityNodeData | null;
        // 只在业务数据改变时才更新 DataSet，防止物理引擎重新计算坐标引起鬼畜抖动
        if (
          existing && (
            existing.label !== node.label ||
            existing.isExpanded !== node.isExpanded ||
            existing.description !== node.description ||
            existing.type !== node.type ||
            existing.x !== node.x ||
            existing.y !== node.y ||
            JSON.stringify(existing.properties) !== JSON.stringify(node.properties) ||
            JSON.stringify(existing.color) !== JSON.stringify(resolvedColor)
          )
        ) {
          nodesToUpdate.push({
            id: node.id,
            label: node.label,
            isExpanded: node.isExpanded,
            properties: node.properties,
            description: node.description,
            type: node.type,
            color: resolvedColor,
            x: node.x,
            y: node.y,
          });
        }
      }
    });

    // 3. 找出需要删除的节点
    currentIdsSet.forEach(id => {
      if (!storeNodeIdsSet.has(id.toString())) nodesToRemove.push(id);
    });

    // 4. 执行批量操作 (Batch update)，避免频繁触发重新渲染
    if (nodesToAdd.length > 0) nodesDataSet.current.add(nodesToAdd);
    if (nodesToUpdate.length > 0) nodesDataSet.current.update(nodesToUpdate);
    if (nodesToRemove.length > 0) nodesDataSet.current.remove(nodesToRemove);


    // --- 边 (Edges) 数据的同步，采取相同的高性能批量处理策略 ---
    const currentEdgeIdsSet = new Set(edgesDataSet.current.getIds() as (string | number)[]);
    const storeEdgeIdsSet = new Set(edges.map(e => e.id));
    
    const edgesToAdd: EdgeData[] = [];
    const edgesToUpdate: EdgeData[] = [];
    const edgesToRemove: (string | number)[] = [];

    edges.forEach(edge => {
      if (!currentEdgeIdsSet.has(edge.id)) {
        edgesToAdd.push(edge);
      } else {
        const existing = edgesDataSet.current.get(edge.id) as EdgeData | null;
        if (existing && (existing.label !== edge.label || existing.from !== edge.from || existing.to !== edge.to)) {
          edgesToUpdate.push({ id: edge.id, label: edge.label, from: edge.from, to: edge.to });
        }
      }
    });

    currentEdgeIdsSet.forEach(id => {
      if (!storeEdgeIdsSet.has(id.toString())) edgesToRemove.push(id);
    });

    if (edgesToAdd.length > 0) edgesDataSet.current.add(edgesToAdd);
    if (edgesToUpdate.length > 0) edgesDataSet.current.update(edgesToUpdate);
    if (edgesToRemove.length > 0) edgesDataSet.current.remove(edgesToRemove);

  }, [categories, nodes, edges]);

  // 初始化 vis-network 实例
  useEffect(() => {
    if (!containerRef.current) return;

    // 【性能优化】配置引擎参数
    const options = {
      layout: {
        // 关闭 improvedLayout：当节点数量 > 150 时，improvedLayout 会极其消耗性能并导致浏览器卡死
        improvedLayout: false, 
      },
      nodes: {
        shape: 'box',
        margin: { top: 12, right: 20, bottom: 12, left: 20 },
        shapeProperties: { borderRadius: 24 }, 
        font: {
          size: 15,
          face: 'system-ui, -apple-system, sans-serif',
          multi: true,
          bold: { color: '#0f172a' }
        },
        borderWidth: 2,
        shadow: { enabled: true, color: 'rgba(0,0,0,0.08)', size: 12, x: 0, y: 4 }
      },
      edges: {
        width: 2,
        smooth: { enabled: true, type: 'continuous', roundness: 0.5 }, // 使用连续曲线以获得更好的展示效果
        color: { color: '#94a3b8', highlight: '#3b82f6', hover: '#64748b' },
        font: { size: 12, color: '#475569', strokeWidth: 3, strokeColor: '#ffffff', align: 'horizontal' }
      },
      physics: {
        enabled: true,
        solver: 'forceAtlas2Based', // ForceAtlas2 适合大规模网络的聚类排版
        forceAtlas2Based: {
          gravitationalConstant: -80,
          centralGravity: 0.01,
          springLength: 150,
          springConstant: 0.08,
          damping: 0.4,
          avoidOverlap: 0 // 保持 0，否则万级节点时计算重叠会卡顿
        },
        stabilization: { 
          enabled: true,
          iterations: 150, // 初始化稳定迭代次数
          updateInterval: 50
        }
      },
      interaction: {
        hover: true,
        tooltipDelay: 200,
        zoomView: true,
        dragView: true,
        hideEdgesOnDrag: true, // 【性能优化】拖拽画布时隐藏连线，极大提升大规模图谱的帧率 (FPS)
        hideNodesOnDrag: false,
      },
      manipulation: {
        enabled: false // 完全关闭默认控制面板，采用我们的自定义蓝色拖拽圆点
      }
    };

    const data = {
      nodes: nodesDataSet.current,
      edges: edgesDataSet.current
    };

    networkRef.current = new Network(containerRef.current, data, options);

    // 【性能优化】当图形初始稳定后，如果是极大规模图谱（如10000+节点），直接关闭物理引擎节省CPU
    networkRef.current.on('stabilizationIterationsDone', () => {
      const currentNodesCount = nodesDataSet.current.length;
      if (currentNodesCount > 500) {
        networkRef.current?.setOptions({ physics: { enabled: false } });
      }
    });

    // 交互事件监听
    networkRef.current.on('click', (params: { nodes: string[], edges: string[] }) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0] as string;
        setSelectedNodeId(nodeId);
        setSelectedEdgeId(null);
        
        const clickedNode = nodesDataSet.current.get(nodeId) as EntityNodeData | null;
        // 只有非属性节点才触发这个逻辑
        if (clickedNode && clickedNode.type !== 'property' && clickedNode.properties && clickedNode.properties.length > 0) {
          if (clickedNode.isExpanded) {
            collapsePropertyNodes(clickedNode);
          } else {
            spawnPropertyNodes(clickedNode);
          }
        }
      } else if (params.edges.length > 0) {
        setSelectedEdgeId(params.edges[0] as string);
        setSelectedNodeId(null);
      } else {
        setSelectedNodeId(null);
        setSelectedEdgeId(null);
      }
    });

    networkRef.current.on('deselectNode', () => {
      if (connectDotRef.current) {
        connectDotRef.current.style.display = 'none';
        connectDotRef.current.style.opacity = '0';
      }
    });

    networkRef.current.on('dragEnd', (params: { nodes: string[] }) => {
      if (!networkRef.current || params.nodes.length === 0) {
        return;
      }

      syncNodePositionsToStore(params.nodes.map((id) => String(id)));
    });

    // 渲染回调：用于手动绘制连接圆点和拖拽时的虚线
    networkRef.current.on('afterDrawing', (ctx: CanvasRenderingContext2D) => {
      const state = useEditorStore.getState();
      const selectedId = state.selectedNodeId;
      
      // 1. 定位连接圆点 (Connect Dot)
      if (selectedId && !selectedId.includes('-prop-') && networkRef.current) {
        const pos = networkRef.current.getPositions([selectedId])[selectedId];
        if (pos) {
          const domPos = networkRef.current.canvasToDOM(pos);
          const box = networkRef.current.getBoundingBox(selectedId);
          const topCanvas = box.top;
          const domTop = networkRef.current.canvasToDOM({x: pos.x, y: topCanvas});
          
          if (connectDotRef.current) {
            connectDotRef.current.style.display = 'flex';
            connectDotRef.current.style.left = `${domPos.x}px`;
            connectDotRef.current.style.top = `${domTop.y}px`;
            setTimeout(() => {
              if (connectDotRef.current) connectDotRef.current.style.opacity = '1';
            }, 10);
          }
        }
      } else {
        if (connectDotRef.current) {
          connectDotRef.current.style.opacity = '0';
          setTimeout(() => {
            if (connectDotRef.current && connectDotRef.current.style.opacity === '0') {
              connectDotRef.current.style.display = 'none';
            }
          }, 150);
        }
      }

      // 2. 绘制拖拽时的动态指示线
      if (drawingEdgeRef.current.from && networkRef.current) {
        const fromPos = networkRef.current.getPositions([drawingEdgeRef.current.from])[drawingEdgeRef.current.from];
        if (fromPos) {
          const toCanvas = networkRef.current.DOMtoCanvas({
            x: drawingEdgeRef.current.toX, 
            y: drawingEdgeRef.current.toY
          });
          
          ctx.save();
          ctx.beginPath();
          ctx.moveTo(fromPos.x, fromPos.y);
          ctx.lineTo(toCanvas.x, toCanvas.y);
          ctx.strokeStyle = '#3b82f6';
          ctx.lineWidth = 3;
          ctx.setLineDash([8, 6]);
          ctx.stroke();

          ctx.beginPath();
          ctx.arc(toCanvas.x, toCanvas.y, 6, 0, 2 * Math.PI);
          ctx.fillStyle = '#3b82f6';
          ctx.fill();
          ctx.restore();
        }
      }
    });

    return () => {
      if (layoutAnimationFrameRef.current !== null) {
        cancelAnimationFrame(layoutAnimationFrameRef.current);
      }
      if (networkRef.current) {
        networkRef.current.destroy();
        networkRef.current = null;
      }
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 处理蓝点拖拽开始事件
  const handleDotPointerDown = (e: React.PointerEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const state = useEditorStore.getState();
    if (!state.selectedNodeId) return;
    
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;

    // 记录初始拖拽位置
    drawingEdgeRef.current = {
      from: state.selectedNodeId,
      toX: e.clientX - rect.left,
      toY: e.clientY - rect.top
    };

    const handlePointerMove = (moveEvt: PointerEvent) => {
      if (!rect) return;
      drawingEdgeRef.current.toX = moveEvt.clientX - rect.left;
      drawingEdgeRef.current.toY = moveEvt.clientY - rect.top;
      networkRef.current?.redraw(); // 触发重绘以更新指示线
    };

    const handlePointerUp = (upEvt: PointerEvent) => {
      window.removeEventListener('pointermove', handlePointerMove);
      window.removeEventListener('pointerup', handlePointerUp);
      
      const domX = upEvt.clientX - rect.left;
      const domY = upEvt.clientY - rect.top;
      const targetNode = networkRef.current?.getNodeAt({x: domX, y: domY});
      
      const fromId = drawingEdgeRef.current.from;
      drawingEdgeRef.current = {from: null, toX: 0, toY: 0};
      networkRef.current?.redraw();

      // 如果目标落点也是一个节点，且不是起点自己，也不是属性节点，则创建关系
      if (targetNode && fromId && targetNode !== fromId && !String(targetNode).includes('-prop-')) {
        const newId = getEdgeId();
        addEdge({
          id: newId,
          from: fromId,
          to: String(targetNode),
          label: '新关系',
          arrows: 'to',
          color: { color: '#94a3b8' }
        });
        setSelectedEdgeId(newId);
        setSelectedNodeId(null);
      }
    };

    window.addEventListener('pointermove', handlePointerMove);
    window.addEventListener('pointerup', handlePointerUp);
  };

  // 生成环绕分布的属性节点
  const spawnPropertyNodes = (parentData: EntityNodeData) => {
    if (!parentData.properties || parentData.properties.length === 0) return;

    // 先清理可能残留的旧属性子节点，防止 "item already exists" 错误
    const currentStore = useEditorStore.getState();
    const existingChildIds = currentStore.nodes
      .filter(n => n.id.startsWith(`${parentData.id}-prop-`))
      .map(n => n.id);

    if (existingChildIds.length > 0) {
      const cleanedNodes = currentStore.nodes.filter(n => !existingChildIds.includes(n.id));
      const cleanedEdges = currentStore.edges.filter(e => !existingChildIds.includes(e.to));
      setNodes(cleanedNodes);
      setEdges(cleanedEdges);
    }

    const newNodes: EntityNodeData[] = [];
    const newEdges: EdgeData[] = [];
    const parentPos = networkRef.current?.getPositions([parentData.id])[parentData.id] || { x: 0, y: 0 };
    
    const count = parentData.properties.length;
    const radius = 130;
    
    // 利用三角函数计算圆形排布坐标
    parentData.properties.forEach((prop, i) => {
      const angle = (i / count) * 2 * Math.PI;
      const childX = parentPos.x + radius * Math.cos(angle);
      const childY = parentPos.y + radius * Math.sin(angle);
      
      const childId = `${parentData.id}-prop-${i}`;
      
      newNodes.push({
        id: childId,
        label: prop.name,
        type: 'property',
        valueType: prop.type,
        x: childX,
        y: childY,
        shape: 'circle',
        color: PROPERTY_NODE_COLOR,
        font: { color: getFontColor(), size: 12 }
      });
      
      newEdges.push({
        id: `${parentData.id}-edge-${i}`,
        from: parentData.id,
        to: childId,
        dashes: true, // 属性连线用虚线
        color: { color: '#cbd5e1' },
        arrows: ''
      });
    });

    updateNodeData(parentData.id, { isExpanded: true });
    addNodes(newNodes);
    addEdges(newEdges);
  };

  // 收起并删除环绕的属性节点
  const collapsePropertyNodes = (parentData: EntityNodeData) => {
    if (!parentData.properties) return;
    
    const currentStore = useEditorStore.getState();
    const childIds = parentData.properties.map((_, i) => `${parentData.id}-prop-${i}`);
    
    // 过滤掉当前节点的所有属性子节点和相关的连线
    const remainingNodes = currentStore.nodes.filter(n => !childIds.includes(n.id));
    const remainingEdges = currentStore.edges.filter(e => !childIds.includes(e.to));
    
    setNodes(remainingNodes);
    setEdges(remainingEdges);
    updateNodeData(parentData.id, { isExpanded: false });
  };

  // 画布自动适应大小
  const handleFitCanvas = () => {
    if (networkRef.current) {
      networkRef.current.fit({
        animation: {
          duration: 500,
          easingFunction: 'easeInOutQuad'
        }
      });
    }
  };

  const collapseAllPropertyNodes = useCallback(() => {
    const state = useEditorStore.getState();
    const propertyNodeIds = state.nodes
      .filter((node) => node.type === 'property' || node.id.includes('-prop-'))
      .map((node) => node.id);

    if (propertyNodeIds.length === 0) {
      return;
    }

    setNodes(
      state.nodes
        .filter((node) => !propertyNodeIds.includes(node.id))
        .map((node) => ({ ...node, isExpanded: false }))
    );
    setEdges(
      state.edges.filter(
        (edge) => !propertyNodeIds.includes(edge.from) && !propertyNodeIds.includes(edge.to)
      )
    );
  }, [setEdges, setNodes]);

  const getRenderableEntityNodes = useCallback(() => {
    const state = useEditorStore.getState();
    return state.nodes.filter((node) => node.type !== 'property');
  }, []);

  const getLayoutCenter = useCallback((nodeIds: string[]): CanvasPoint => {
    if (!networkRef.current || nodeIds.length === 0) {
      return { x: 0, y: 0 };
    }

    const positions = networkRef.current.getPositions(nodeIds);
    const points = nodeIds
      .map((id) => positions[id])
      .filter((point): point is CanvasPoint => Boolean(point));

    if (points.length === 0) {
      return { x: 0, y: 0 };
    }

    const minX = Math.min(...points.map((point) => point.x));
    const maxX = Math.max(...points.map((point) => point.x));
    const minY = Math.min(...points.map((point) => point.y));
    const maxY = Math.max(...points.map((point) => point.y));

    return {
      x: (minX + maxX) / 2,
      y: (minY + maxY) / 2,
    };
  }, []);

  const captureLayoutSnapshot = useCallback((nodeIds: string[]) => {
    if (!networkRef.current || nodeIds.length === 0) {
      layoutRestoreSnapshotRef.current = null;
      setCanRestoreLayout(false);
      return;
    }

    const positions = networkRef.current.getPositions(nodeIds);
    const snapshot = nodeIds.reduce<Record<string, CanvasPoint>>((result, id) => {
      const point = positions[id];
      if (point) {
        result[id] = { x: point.x, y: point.y };
      }
      return result;
    }, {});

    layoutRestoreSnapshotRef.current = Object.keys(snapshot).length > 0 ? snapshot : null;
    setCanRestoreLayout(Object.keys(snapshot).length > 0);
  }, []);

  const animateNodesToLayout = useCallback(
    (
      targetPositions: Record<string, CanvasPoint>,
      options: {
        fitAfterAnimation?: boolean;
        onComplete?: (nodeIds: string[]) => void;
      } = {}
    ) => {
      if (!networkRef.current) {
        return;
      }

      const nodeIds = Object.keys(targetPositions);
      if (nodeIds.length === 0) {
        return;
      }

      if (layoutAnimationFrameRef.current !== null) {
        cancelAnimationFrame(layoutAnimationFrameRef.current);
        layoutAnimationFrameRef.current = null;
      }
      setInteractivePhysicsEnabled(false);

      const startPositions = networkRef.current.getPositions(nodeIds);
      const startedAt = performance.now();

      const step = (now: number) => {
        if (!networkRef.current) {
          return;
        }

        const progress = Math.min(1, (now - startedAt) / LAYOUT_ANIMATION_DURATION);
        const eased = progress >= 1 ? 1 : easeOutBack(progress);

        nodeIds.forEach((id) => {
          const start = startPositions[id] || targetPositions[id];
          const target = targetPositions[id];
          const nextX = start.x + (target.x - start.x) * eased;
          const nextY = start.y + (target.y - start.y) * eased;
          networkRef.current?.moveNode(id, nextX, nextY);
        });

        if (progress < 1) {
          layoutAnimationFrameRef.current = requestAnimationFrame(step);
          return;
        }

        const state = useEditorStore.getState();
        setNodes(
          state.nodes.map((node) => {
            const target = targetPositions[node.id];
            if (!target) {
              return node;
            }
            return {
              ...node,
              x: target.x,
              y: target.y,
            };
          })
        );

        if (options.fitAfterAnimation !== false) {
          networkRef.current?.fit({
            animation: {
              duration: 320,
              easingFunction: 'easeInOutQuad',
            },
          });
        }
        layoutAnimationFrameRef.current = null;
        options.onComplete?.(nodeIds);
      };

      layoutAnimationFrameRef.current = requestAnimationFrame(step);
    },
    [setInteractivePhysicsEnabled, setNodes]
  );

  const handleArrangeCircle = useCallback(() => {
    collapseAllPropertyNodes();
    const entityNodes = getRenderableEntityNodes();
    if (!networkRef.current || entityNodes.length <= 1) {
      return;
    }

    if (!arrangedInteractionModeRef.current) {
      captureLayoutSnapshot(entityNodes.map((node) => node.id));
    }
    arrangedInteractionModeRef.current = true;
    const center = getLayoutCenter(entityNodes.map((node) => node.id));
    const radius = Math.max(220, Math.min(520, entityNodes.length * 34));
    const targetPositions: Record<string, CanvasPoint> = {};

    entityNodes.forEach((node, index) => {
      const angle = -Math.PI / 2 + (index / entityNodes.length) * 2 * Math.PI;
      targetPositions[node.id] = {
        x: center.x + radius * Math.cos(angle),
        y: center.y + radius * Math.sin(angle),
      };
    });

    animateNodesToLayout(targetPositions, { fitAfterAnimation: false });
  }, [animateNodesToLayout, captureLayoutSnapshot, collapseAllPropertyNodes, getLayoutCenter, getRenderableEntityNodes]);

  const handleArrangeGrid = useCallback(() => {
    collapseAllPropertyNodes();
    const entityNodes = getRenderableEntityNodes();
    if (!networkRef.current || entityNodes.length <= 1) {
      return;
    }

    if (!arrangedInteractionModeRef.current) {
      captureLayoutSnapshot(entityNodes.map((node) => node.id));
    }
    arrangedInteractionModeRef.current = true;
    const center = getLayoutCenter(entityNodes.map((node) => node.id));
    const columnCount = Math.ceil(Math.sqrt(entityNodes.length));
    const rowCount = Math.ceil(entityNodes.length / columnCount);
    const gapX = 240;
    const gapY = 170;
    const startX = center.x - ((columnCount - 1) * gapX) / 2;
    const startY = center.y - ((rowCount - 1) * gapY) / 2;
    const targetPositions: Record<string, CanvasPoint> = {};

    entityNodes.forEach((node, index) => {
      const row = Math.floor(index / columnCount);
      const column = index % columnCount;
      targetPositions[node.id] = {
        x: startX + column * gapX,
        y: startY + row * gapY,
      };
    });

    animateNodesToLayout(targetPositions, { fitAfterAnimation: false });
  }, [animateNodesToLayout, captureLayoutSnapshot, collapseAllPropertyNodes, getLayoutCenter, getRenderableEntityNodes]);

  const handleRestoreLayout = useCallback(() => {
    collapseAllPropertyNodes();
    const snapshot = layoutRestoreSnapshotRef.current;
    if (!snapshot) {
      return;
    }

    const entityNodeIds = new Set(getRenderableEntityNodes().map((node) => node.id));
    const restorablePositions = Object.entries(snapshot).reduce<Record<string, CanvasPoint>>((result, [id, point]) => {
      if (entityNodeIds.has(id)) {
        result[id] = point;
      }
      return result;
    }, {});

    if (Object.keys(restorablePositions).length === 0) {
      layoutRestoreSnapshotRef.current = null;
      setCanRestoreLayout(false);
      return;
    }

    animateNodesToLayout(restorablePositions, {
      fitAfterAnimation: false,
      onComplete: () => {
        arrangedInteractionModeRef.current = false;
        setInteractivePhysicsEnabled(true);
      },
    });
    layoutRestoreSnapshotRef.current = null;
    setCanRestoreLayout(false);
  }, [animateNodesToLayout, collapseAllPropertyNodes, getRenderableEntityNodes, setInteractivePhysicsEnabled]);

  // 处理从左侧面板拖拽实体到画布上的事件
  const onDragOver = useCallback((event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'copy';
  }, []);

  const onDrop = useCallback(
    (event: DragEvent<HTMLDivElement>) => {
      event.preventDefault();

      const type = event.dataTransfer.getData('application/reactflow') as EntityNodeType;
      const label = event.dataTransfer.getData('application/reactflow-label');
      const templateId = event.dataTransfer.getData('application/reactflow-templateId');

      if (!type || !networkRef.current) return;

      const rect = containerRef.current?.getBoundingClientRect();
      if (!rect) return;

      // 将 DOM 坐标转换为 Canvas 内部真实坐标
      const canvasPos = networkRef.current.DOMtoCanvas({
        x: event.clientX - rect.left,
        y: event.clientY - rect.top
      });

      const {
        categories: allCategories,
        templates: allTemplates,
        nodes: currentNodes,
      } = useEditorStore.getState();

      const existingNode = templateId
        ? currentNodes.find((node) => node.templateId === templateId && node.type !== 'property')
        : undefined;
      if (existingNode) {
        setSelectedNodeId(existingNode.id);
        setSelectedEdgeId(null);
        networkRef.current.selectNodes([existingNode.id]);
        return;
      }

      const nodeColor = resolveTemplateNodeColor(templateId || null, type, allTemplates, allCategories);

      const newNode: EntityNodeData = {
        id: getId(),
        templateId: templateId || undefined,
        label: label || `New ${type}`,
        type,
        properties: [{ id: `prop-${getId()}`, name: 'id', type: 'string' }],
        description: `新建的一个 ${type} 实体。`,
        x: canvasPos.x,
        y: canvasPos.y,
        shape: 'box',
        shapeProperties: { borderRadius: 24 },
        color: nodeColor,
        font: { color: getFontColor() },
        isExpanded: false
      };

      addNode(newNode);
    },
    [addNode, setSelectedEdgeId, setSelectedNodeId]
  );

  return (
    <div 
      className="flex-1 h-full w-full relative bg-[#f8fafc] overflow-hidden" 
      onDragOver={onDragOver}
      onDrop={onDrop}
    >
      {/* 隐藏原生 vis 控制栏 */}
      <style dangerouslySetInnerHTML={{__html: `
        .vis-manipulation { display: none !important; }
        .vis-edit-mode { display: none !important; }
        .vis-close { display: none !important; }
      `}} />
      <div ref={containerRef} className="w-full h-full outline-none" />
      
      {/* 自定义的拖拽连接点覆盖层 */}
      <div
        ref={connectDotRef}
        onPointerDown={handleDotPointerDown}
        className="absolute z-10 w-10 h-10 cursor-crosshair flex items-center justify-center transform -translate-x-1/2 -translate-y-1/2 group"
        style={{ display: 'none', opacity: 0, touchAction: 'none' }}
        title="拉出以建立关系"
      >
        <div className="w-4 h-4 bg-blue-500 rounded-full shadow-md border-2 border-white flex items-center justify-center group-hover:scale-125 group-hover:bg-blue-600 transition-all pointer-events-none">
          <div className="w-1.5 h-1.5 bg-white rounded-full pointer-events-none"></div>
        </div>
      </div>

      <div className="absolute bottom-4 right-4 flex flex-col gap-2">
        <button
          onClick={handleRestoreLayout}
          disabled={!canRestoreLayout}
          className="p-3 bg-white hover:bg-slate-50 rounded-lg shadow-md border border-slate-200 transition-all hover:shadow-lg group disabled:cursor-not-allowed disabled:opacity-45 disabled:hover:bg-white disabled:hover:shadow-md"
          title="恢复到排列前布局"
        >
          <Undo2 className={`w-5 h-5 transition-colors ${canRestoreLayout ? 'text-slate-600 group-hover:text-blue-600' : 'text-slate-400'}`} />
        </button>
        <button
          onClick={handleArrangeCircle}
          className="p-3 bg-white hover:bg-slate-50 rounded-lg shadow-md border border-slate-200 transition-all hover:shadow-lg group"
          title="圆形排列节点"
        >
          <Orbit className="w-5 h-5 text-slate-600 group-hover:text-blue-600 transition-colors" />
        </button>
        <button
          onClick={handleArrangeGrid}
          className="p-3 bg-white hover:bg-slate-50 rounded-lg shadow-md border border-slate-200 transition-all hover:shadow-lg group"
          title="方形队列排列节点"
        >
          <Blocks className="w-5 h-5 text-slate-600 group-hover:text-blue-600 transition-colors" />
        </button>
        <button
          onClick={handleFitCanvas}
          className="p-3 bg-white hover:bg-slate-50 rounded-lg shadow-md border border-slate-200 transition-all hover:shadow-lg group"
          title="自适应视图"
        >
          <ScanSearch className="w-5 h-5 text-slate-600 group-hover:text-blue-600 transition-colors" />
        </button>
      </div>
    </div>
  );
}
