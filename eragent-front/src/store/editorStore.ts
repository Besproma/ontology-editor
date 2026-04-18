import { create } from 'zustand';

export type EntityNodeType = string;

export type VisColor = {
  background: string;
  border: string;
  highlight: { background: string; border: string };
};

export type EntityCategoryData = {
  id: string;
  code?: string;
  name: string;
  color?: string;
  colorClass: string;
  visColor: VisColor;
};

export type PropertyData = {
  id: string;
  name: string;
  type: string;
  categoryId?: string;
  tagIds?: string[];
  description?: string;
  propTypeCode?: string;
  sourceMetadataColumnName?: string;
  constraints?: Record<string, unknown>;
};

export type EntityNodeData = {
  id: string;
  label: string;
  type: EntityNodeType;
  templateId?: string;
  properties?: Array<PropertyData>;
  valueType?: string;
  tags?: string[];
  description?: string;
  domainCode?: string;
  sourceMetadataTableName?: string;
  x?: number;
  y?: number;
  color?: string | VisColor;
  shape?: string;
  shapeProperties?: { borderRadius: number };
  font?: { color: string; size?: number; multi?: boolean; bold?: { color: string } };
  isExpanded?: boolean;
};

export type EdgeData = {
  id: string;
  from: string;
  to: string;
  label?: string;
  color?: { color: string };
  arrows?: string;
  dashes?: boolean;
  relationCategoryId?: string;
  relationTagIds?: string[];
  relationTypeCode?: string;
  sourcePropCode?: string;
  targetPropCode?: string;
  description?: string;
  cardinality?: string;
  isTransitive?: boolean;
  isSymmetric?: boolean;
  sourceFilterContent?: Record<string, unknown>;
  targetFilterContent?: Record<string, unknown>;
  joinConditionContent?: Record<string, unknown>;
  relationAttributes?: Record<string, unknown>;
};

export type NodeTemplate = {
  id: string;
  code?: string;
  type: EntityNodeType;
  label: string;
  description: string;
  colorClass: string;
  visColor: VisColor;
};

export type PropertyCategory = {
  id: string;
  code: string;
  name_cn: string;
  color?: string;
  sort_order: number;
  is_active: boolean;
};

export type BusinessTag = {
  id: string;
  code: string;
  name_cn: string;
  color?: string;
  icon?: string;
  description?: string;
  is_active: boolean;
};

export type RelationCategory = {
  id: string;
  code: string;
  name_cn: string;
  description?: string;
  sort_order: number;
};

interface EditorState {
  categories: EntityCategoryData[];
  propertyCategories: PropertyCategory[];
  businessTags: BusinessTag[];
  relationCategories: RelationCategory[];
  nodes: EntityNodeData[];
  edges: EdgeData[];
  selectedNodeId: string | null;
  selectedEdgeId: string | null;
  templates: NodeTemplate[];

  setCategories: (categories: EntityCategoryData[]) => void;
  addCategory: (cat: EntityCategoryData) => void;
  updateCategory: (id: string, data: Partial<EntityCategoryData>) => void;
  deleteCategory: (id: string) => void;

  setPropertyCategories: (categories: PropertyCategory[]) => void;
  setBusinessTags: (tags: BusinessTag[]) => void;
  setRelationCategories: (categories: RelationCategory[]) => void;

  setNodes: (nodes: EntityNodeData[]) => void;
  setEdges: (edges: EdgeData[]) => void;
  addNode: (node: EntityNodeData) => void;
  addEdge: (edge: EdgeData) => void;
  addNodes: (nodes: EntityNodeData[]) => void;
  addEdges: (edges: EdgeData[]) => void;
  updateNodeData: (id: string, data: Partial<EntityNodeData>) => void;
  updateEdgeData: (id: string, data: Partial<EdgeData>) => void;
  deleteNode: (id: string) => void;
  deleteEdge: (id: string) => void;
  setSelectedNodeId: (id: string | null) => void;
  setSelectedEdgeId: (id: string | null) => void;
  setTemplates: (templates: NodeTemplate[]) => void;
  addTemplate: (template: NodeTemplate) => void;
  updateTemplate: (id: string, data: Partial<NodeTemplate>) => void;
  deleteTemplate: (id: string) => void;
}

const initialCategories: EntityCategoryData[] = [
  { id: 'document', code: 'EC_DOCUMENT', name: '文档实体', color: '#10B981', colorClass: 'bg-emerald-100 border-emerald-500 text-emerald-900', visColor: { background: '#d1fae5', border: '#10b981', highlight: { background: '#a7f3d0', border: '#059669' } } },
  { id: 'participant', code: 'EC_PARTICIPANT', name: '参与者', color: '#3B82F6', colorClass: 'bg-blue-100 border-blue-500 text-blue-900', visColor: { background: '#dbeafe', border: '#3b82f6', highlight: { background: '#bfdbfe', border: '#2563eb' } } },
  { id: 'concept', code: 'EC_CONCEPT', name: '业务概念', color: '#F59E0B', colorClass: 'bg-amber-100 border-amber-500 text-amber-900', visColor: { background: '#fef3c7', border: '#f59e0b', highlight: { background: '#fde68a', border: '#d97706' } } },
  { id: 'event', code: 'EC_EVENT', name: '事件阶段', color: '#A855F7', colorClass: 'bg-purple-100 border-purple-500 text-purple-900', visColor: { background: '#f3e8ff', border: '#a855f7', highlight: { background: '#e9d5ff', border: '#9333ea' } } },
];

const initialTemplates: NodeTemplate[] = [
  {
    id: 'tpl-1',
    code: 'TPL_DOCUMENT',
    type: 'document',
    label: '文档 (Document)',
    description: '采购订单 (PO)、发票 (Invoice)、合同等',
    colorClass: 'bg-emerald-100 border-emerald-500 text-emerald-900',
    visColor: { background: '#d1fae5', border: '#10b981', highlight: { background: '#a7f3d0', border: '#059669' } }
  },
  {
    id: 'tpl-2',
    code: 'TPL_PARTICIPANT',
    type: 'participant',
    label: '参与者 (Participant)',
    description: '供应商、采购员、员工等',
    colorClass: 'bg-blue-100 border-blue-500 text-blue-900',
    visColor: { background: '#dbeafe', border: '#3b82f6', highlight: { background: '#bfdbfe', border: '#2563eb' } }
  },
  {
    id: 'tpl-3',
    code: 'TPL_CONCEPT',
    type: 'concept',
    label: '概念 (Concept)',
    description: '品类、地点、部门等',
    colorClass: 'bg-amber-100 border-amber-500 text-amber-900',
    visColor: { background: '#fef3c7', border: '#f59e0b', highlight: { background: '#fde68a', border: '#d97706' } }
  },
  {
    id: 'tpl-4',
    code: 'TPL_EVENT',
    type: 'event',
    label: '事件 (Event)',
    description: '支付、交付、审批等',
    colorClass: 'bg-purple-100 border-purple-500 text-purple-900',
    visColor: { background: '#f3e8ff', border: '#a855f7', highlight: { background: '#e9d5ff', border: '#9333ea' } }
  },
];

const initialNodes: EntityNodeData[] = [];

const initialEdges: EdgeData[] = [];

export const useEditorStore = create<EditorState>((set, get) => ({
  categories: initialCategories,
  propertyCategories: [],
  businessTags: [],
  relationCategories: [],
  nodes: initialNodes,
  edges: initialEdges,
  selectedNodeId: null,
  selectedEdgeId: null,
  templates: initialTemplates,

  setCategories: (categories) => set({ categories }),
  addCategory: (cat) => set({ categories: [...get().categories, cat] }),
  updateCategory: (id, data) => set({
    categories: get().categories.map((c) => c.id === id ? { ...c, ...data } : c)
  }),
  deleteCategory: (id) => set({
    categories: get().categories.filter((c) => c.id !== id)
  }),

  setPropertyCategories: (propertyCategories) => set({ propertyCategories }),
  setBusinessTags: (businessTags) => set({ businessTags }),
  setRelationCategories: (relationCategories) => set({ relationCategories }),

  setNodes: (nodes) => set({ nodes }),
  setEdges: (edges) => set({ edges }),
  addNode: (node) => set({ nodes: [...get().nodes, node] }),
  addEdge: (edge) => set({ edges: [...get().edges, edge] }),
  addNodes: (newNodes) => set({ nodes: [...get().nodes, ...newNodes] }),
  addEdges: (newEdges) => set({ edges: [...get().edges, ...newEdges] }),
  
  updateNodeData: (id, data) => {
    let updatedNodes = get().nodes.map((node) => node.id === id ? { ...node, ...data } : node);
    let updatedEdges = get().edges;

    // 当 isExpanded 被设为 false 时，同步清理该节点的所有属性子节点和对应的连线
    if (data.isExpanded === false) {
      const childPrefix = `${id}-prop-`;
      const hasChildren = updatedNodes.some(n => n.id.startsWith(childPrefix));
      if (hasChildren) {
        updatedNodes = updatedNodes.filter(n => !n.id.startsWith(childPrefix));
        updatedEdges = updatedEdges.filter(e => !e.to.startsWith(childPrefix));
      }
    }

    set({ nodes: updatedNodes, edges: updatedEdges });
  },
  
  updateEdgeData: (id, data) => set({
    edges: get().edges.map((edge) => edge.id === id ? { ...edge, ...data } : edge)
  }),

  deleteNode: (id) => {
    const state = get();
    // Also remove property nodes spawned from this node
    const childIds = state.nodes.filter(n => n.id.startsWith(`${id}-prop-`)).map(n => n.id);
    const idsToRemove = [id, ...childIds];
    
    set({
      nodes: state.nodes.filter((node) => !idsToRemove.includes(node.id)),
      edges: state.edges.filter((edge) => !idsToRemove.includes(edge.from) && !idsToRemove.includes(edge.to)),
      selectedNodeId: state.selectedNodeId === id ? null : state.selectedNodeId
    });
  },

  deleteEdge: (id) => {
    const state = get();
    const edgeToDelete = state.edges.find(e => e.id === id);
    if (!edgeToDelete) return;

    // If it's a property edge, we must also delete the property node
    if (edgeToDelete.dashes === true && edgeToDelete.to.includes('-prop-')) {
      const propertyNodeId = edgeToDelete.to;
      const parentNodeId = edgeToDelete.from;
      
      const parentNode = state.nodes.find(n => n.id === parentNodeId);
      
      // Update the parent node's property list by removing the corresponding property
      let updatedParentNodes = state.nodes;
      if (parentNode && parentNode.properties) {
        // Extract the index from the property node ID (format: parentId-prop-index)
        const propIndexStr = propertyNodeId.split('-prop-')[1];
        const propIndex = parseInt(propIndexStr, 10);
        
        if (!isNaN(propIndex) && propIndex >= 0 && propIndex < parentNode.properties.length) {
          const newProps = [...parentNode.properties];
          newProps.splice(propIndex, 1);
          
          updatedParentNodes = state.nodes.map(n => {
            if (n.id === parentNodeId) {
              return { ...n, properties: newProps };
            }
            return n;
          });
        }
      }

      set({
        nodes: updatedParentNodes.filter(n => n.id !== propertyNodeId),
        edges: state.edges.filter(e => e.id !== id),
        selectedEdgeId: state.selectedEdgeId === id ? null : state.selectedEdgeId,
        selectedNodeId: parentNodeId // Return focus to parent
      });
    } else {
      // Normal edge deletion
      set({
        edges: state.edges.filter((edge) => edge.id !== id),
        selectedEdgeId: state.selectedEdgeId === id ? null : state.selectedEdgeId,
        selectedNodeId: state.selectedNodeId || edgeToDelete.from // Try to return focus to source node
      });
    }
  },

  setSelectedNodeId: (id) => set({ selectedNodeId: id, selectedEdgeId: id ? null : get().selectedEdgeId }),
  setSelectedEdgeId: (id) => set({ selectedEdgeId: id, selectedNodeId: id ? null : get().selectedNodeId }),

  setTemplates: (templates) => set({ templates }),
  addTemplate: (template) => set({ templates: [...get().templates, template] }),
  updateTemplate: (id, data) => set({
    templates: get().templates.map(t => t.id === id ? { ...t, ...data } : t)
  }),
  deleteTemplate: (id) => set({
    templates: get().templates.filter(t => t.id !== id)
  }),
}));
