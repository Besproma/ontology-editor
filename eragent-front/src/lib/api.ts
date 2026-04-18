const API_BASE_URL = import.meta.env.VITE_EDITOR_API_BASE || '/api/v1/editor';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export type EntityCategory = {
  id: string;
  code: string;
  name: string;
  name_cn: string;
  color?: string;
  icon?: string;
  description?: string;
  sort_order: number;
  is_active: boolean;
};

export type DomainCatalog = {
  id: string;
  code: string;
  name_cn: string;
  description?: string;
  is_active: boolean;
};

export type EntityTemplate = {
  id: string;
  code: string;
  name_cn: string;
  category_id: string;
  description?: string;
  metadata_col?: {
    colorClass?: string;
    visColor?: {
      background: string;
      border: string;
      highlight: { background: string; border: string };
    };
  };
};

export type PropertyCategory = {
  id: string;
  code: string;
  name_cn: string;
  color?: string;
  sort_order: number;
  is_active: boolean;
};

export type PropertyTypeCatalog = {
  id: string;
  code: string;
  name_cn: string;
  prop_cat_code: string;
  description?: string;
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

export type RelationTypeCatalog = {
  id: string;
  code: string;
  name_cn: string;
  rel_cat_code: string;
  description?: string;
  cardinality: string;
  is_transitive: boolean;
  is_symmetric: boolean;
  is_active: boolean;
};

export type PropertyCategoryPayload = {
  id?: string;
  code: string;
  name_cn: string;
  color?: string;
  sort_order?: number;
  is_active?: boolean;
};

export type BusinessTagPayload = {
  id?: string;
  code: string;
  name_cn: string;
  color?: string;
  icon?: string;
  description?: string;
  is_active?: boolean;
};

export type EntityCategoryPayload = {
  id?: string;
  code: string;
  name_cn: string;
  color?: string;
  icon?: string;
  description?: string;
  sort_order?: number;
  is_active?: boolean;
};

export type EntityTemplatePayload = {
  id?: string;
  code: string;
  name_cn: string;
  category_id: string;
  description?: string;
  metadata_json?: Record<string, unknown>;
};

export type RecentModel = {
  id: string;
  code: string;
  name: string;
  save_time: string;
  status: string;
};

export type ModelNodeResponse = {
  id: string;
  entity_template_id?: string;
  display_name?: string;
  node_name?: string;
  style_config?: {
    x?: number;
    y?: number;
    color?: unknown;
  };
  metadata_col?: {
    type?: string;
    properties?: unknown[];
    description?: string;
    domainCode?: string;
    sourceMetadataTableName?: string;
  };
};

export type ModelEdgeResponse = {
  id: string;
  source_node_config_id: string;
  target_node_config_id: string;
  edge_name?: string;
  style_config?: {
    arrows?: string;
    dashes?: boolean;
  };
  metadata_col?: {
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
};

export type ModelDetailResponse = {
  id: string;
  code: string;
  name: string;
  save_time: string;
  status: string;
  description?: string;
  nodes?: ModelNodeResponse[];
  edges?: ModelEdgeResponse[];
};

export type ExportResponse = {
  model_id: string;
  target: 'neo4j' | 'bundle';
  filename: string;
  content_type: string;
  content: string;
};

export async function fetchEntityCategories(): Promise<EntityCategory[]> {
  return request<EntityCategory[]>('/categories/entities');
}

export async function fetchDomains(): Promise<DomainCatalog[]> {
  return request<DomainCatalog[]>('/domains');
}

export async function upsertEntityCategory(payload: EntityCategoryPayload): Promise<EntityCategory> {
  return request<EntityCategory>('/categories/entities', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function deleteEntityCategory(categoryId: string): Promise<void> {
  await request<void>(`/categories/entities/${categoryId}`, { method: 'DELETE' });
}

export async function fetchEntityTemplates(): Promise<EntityTemplate[]> {
  return request<EntityTemplate[]>('/templates/entities');
}

export async function upsertEntityTemplate(payload: EntityTemplatePayload): Promise<EntityTemplate> {
  return request<EntityTemplate>('/templates/entities', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function deleteEntityTemplate(templateId: string): Promise<void> {
  await request<void>(`/templates/entities/${templateId}`, { method: 'DELETE' });
}

export async function fetchPropertyCategories(): Promise<PropertyCategory[]> {
  return request<PropertyCategory[]>('/categories/properties');
}

export async function fetchPropertyTypes(): Promise<PropertyTypeCatalog[]> {
  return request<PropertyTypeCatalog[]>('/property-types');
}

export async function fetchBusinessTags(): Promise<BusinessTag[]> {
  return request<BusinessTag[]>('/tags/business');
}

export async function fetchRelationCategories(): Promise<RelationCategory[]> {
  return request<RelationCategory[]>('/categories/relations');
}

export async function fetchRelationTypes(): Promise<RelationTypeCatalog[]> {
  return request<RelationTypeCatalog[]>('/relation-types');
}

export async function upsertPropertyCategory(payload: PropertyCategoryPayload): Promise<PropertyCategory> {
  return request<PropertyCategory>('/categories/properties', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function deletePropertyCategory(categoryId: string): Promise<void> {
  await request<void>(`/categories/properties/${categoryId}`, {
    method: 'DELETE',
  });
}

export async function upsertBusinessTag(payload: BusinessTagPayload): Promise<BusinessTag> {
  return request<BusinessTag>('/tags/business', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function deleteBusinessTag(tagId: string): Promise<void> {
  await request<void>(`/tags/business/${tagId}`, {
    method: 'DELETE',
  });
}

export async function fetchModels(limit = 10): Promise<RecentModel[]> {
  return request<RecentModel[]>(`/models?limit=${limit}`);
}

export async function fetchModelDetail(modelId: string): Promise<ModelDetailResponse> {
  return request<ModelDetailResponse>(`/models/${modelId}`);
}

export async function saveModel(payload: Record<string, unknown>): Promise<RecentModel> {
  return request<RecentModel>('/models', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function exportModel(modelId: string): Promise<ExportResponse> {
  return request<ExportResponse>(`/models/${modelId}/export?target=bundle`);
}

export async function publishCurrentSnapshot(payload: Record<string, unknown>): Promise<ExportResponse> {
  return request<ExportResponse>('/publish', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function importModel(payload: Record<string, unknown>): Promise<RecentModel> {
  return request<RecentModel>('/models/import', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}
