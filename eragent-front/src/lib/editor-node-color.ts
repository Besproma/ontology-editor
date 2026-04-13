import type { EntityCategoryData, NodeTemplate, VisColor } from '@/store/editorStore';

export const DEFAULT_NODE_COLOR: VisColor = {
  background: '#f1f5f9',
  border: '#94a3b8',
  highlight: {
    background: '#e2e8f0',
    border: '#94a3b8',
  },
};

export const PROPERTY_NODE_COLOR: VisColor = {
  background: '#ffffff',
  border: '#94a3b8',
  highlight: {
    background: '#f8fafc',
    border: '#64748b',
  },
};

const LEGACY_TYPE_COLOR_MAP: Record<string, VisColor> = {
  document: {
    background: '#d1fae5',
    border: '#10b981',
    highlight: {
      background: '#a7f3d0',
      border: '#059669',
    },
  },
  participant: {
    background: '#dbeafe',
    border: '#3b82f6',
    highlight: {
      background: '#bfdbfe',
      border: '#2563eb',
    },
  },
  concept: {
    background: '#fef3c7',
    border: '#f59e0b',
    highlight: {
      background: '#fde68a',
      border: '#d97706',
    },
  },
  event: {
    background: '#f3e8ff',
    border: '#a855f7',
    highlight: {
      background: '#e9d5ff',
      border: '#9333ea',
    },
  },
};

export const isVisColor = (value: unknown): value is VisColor => {
  if (!value || typeof value !== 'object') {
    return false;
  }

  const color = value as Partial<VisColor>;
  return (
    typeof color.background === 'string' &&
    typeof color.border === 'string' &&
    !!color.highlight &&
    typeof color.highlight.background === 'string' &&
    typeof color.highlight.border === 'string'
  );
};

export const resolveNodeColor = (
  type: string,
  categories: EntityCategoryData[],
  explicitColor?: unknown,
): VisColor => {
  if (type === 'property') {
    return PROPERTY_NODE_COLOR;
  }

  const categoryColor = categories.find((category) => category.id === type)?.visColor;
  if (categoryColor) {
    return categoryColor;
  }

  if (isVisColor(explicitColor)) {
    return explicitColor;
  }

  return LEGACY_TYPE_COLOR_MAP[type] || DEFAULT_NODE_COLOR;
};

export const resolveTemplateNodeColor = (
  templateId: string | null,
  nodeType: string,
  templates: NodeTemplate[],
  categories: EntityCategoryData[],
): VisColor => {
  const matchedTemplate = templateId
    ? templates.find((template) => template.id === templateId)
    : undefined;

  if (matchedTemplate) {
    return resolveNodeColor(
      matchedTemplate.type,
      categories,
      matchedTemplate.visColor,
    );
  }

  return resolveNodeColor(nodeType, categories);
};
