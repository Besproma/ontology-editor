'use client';

import { memo, useMemo, useState } from 'react';
import { DatabaseZap, Network, Orbit, Tags } from 'lucide-react';

import { AgentGraphCanvas } from '@/components/editor/AgentGraphCanvas';
import { cn } from '@/lib/utils';

type GraphProperty = {
  id: string;
  name?: string;
  data_type?: string;
  description?: string;
  value?: string;
};

type GraphEntity = {
  id: string;
  name?: string;
  description?: string;
  type?: string;
  entity_category?: string;
  node_kind?: string;
  instance_label?: string;
  properties?: GraphProperty[];
};

type GraphRelation = {
  from_id: string;
  from_name?: string;
  relation: string;
  to_id: string;
  to_name?: string;
};

type GraphOverview = {
  stats?: {
    entity_count?: number;
    property_count?: number;
    relation_count?: number;
  };
  sample_entities?: GraphEntity[];
  sample_relations?: GraphRelation[];
};

type InstanceOverview = {
  stats?: {
    instance_count?: number;
    instance_relation_count?: number;
  };
  top_instance_labels?: Array<{
    label?: string;
    count?: number;
  }>;
  sample_instances?: GraphEntity[];
  sample_relations?: GraphRelation[];
};

type GraphContext = {
  query?: string;
  neo4j_available?: boolean;
  message?: string;
  used_keywords?: string[];
  matched_entities?: GraphEntity[];
  related_entities?: GraphEntity[];
  related_relations?: GraphRelation[];
  matched_instances?: GraphEntity[];
  related_instances?: GraphEntity[];
  related_instance_relations?: GraphRelation[];
  overview?: GraphOverview;
  instance_overview?: InstanceOverview;
};

type AgentGraphWorkspaceProps = {
  context: GraphContext;
};

export const AgentGraphWorkspace = memo(function AgentGraphWorkspace({
  context,
}: AgentGraphWorkspaceProps) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const graphRelations = useMemo(() => {
    const ontologyRelations = context.related_relations || [];
    const instanceRelations = context.related_instance_relations || [];
    const liveRelations = [...ontologyRelations, ...instanceRelations];
    if (liveRelations.length > 0) {
      return liveRelations;
    }
    return [
      ...(context.overview?.sample_relations || []),
      ...(context.instance_overview?.sample_relations || []),
    ];
  }, [
    context.instance_overview?.sample_relations,
    context.overview?.sample_relations,
    context.related_instance_relations,
    context.related_relations,
  ]);

  const graphEntities = useMemo(() => {
    const hasLiveMatches =
      (context.matched_entities?.length || 0) > 0 ||
      (context.related_entities?.length || 0) > 0 ||
      (context.matched_instances?.length || 0) > 0 ||
      (context.related_instances?.length || 0) > 0;

    const sourceEntities = hasLiveMatches
      ? [
          ...(context.matched_entities || []),
          ...(context.related_entities || []),
          ...(context.matched_instances || []),
          ...(context.related_instances || []),
        ]
      : [
          ...(context.overview?.sample_entities || []),
          ...(context.instance_overview?.sample_instances || []),
        ];

    const entityMap = new Map<string, GraphEntity>();
    sourceEntities.forEach((entity) => {
      if (!entity?.id) {
        return;
      }
      entityMap.set(entity.id, entity);
    });

    graphRelations.forEach((relation) => {
      if (relation.from_id && !entityMap.has(relation.from_id)) {
        entityMap.set(relation.from_id, {
          id: relation.from_id,
          name: relation.from_name || relation.from_id,
        });
      }
      if (relation.to_id && !entityMap.has(relation.to_id)) {
        entityMap.set(relation.to_id, {
          id: relation.to_id,
          name: relation.to_name || relation.to_id,
        });
      }
    });

    return Array.from(entityMap.values());
  }, [
    context.instance_overview?.sample_instances,
    context.matched_entities,
    context.matched_instances,
    context.overview?.sample_entities,
    context.related_entities,
    context.related_instances,
    graphRelations,
  ]);

  const effectiveSelectedNodeId = useMemo(() => {
    if (selectedNodeId && graphEntities.some((entity) => entity.id === selectedNodeId)) {
      return selectedNodeId;
    }
    return graphEntities[0]?.id || null;
  }, [graphEntities, selectedNodeId]);

  const selectedEntity = useMemo(
    () => graphEntities.find((entity) => entity.id === effectiveSelectedNodeId) || graphEntities[0] || null,
    [effectiveSelectedNodeId, graphEntities]
  );

  const selectedEntityRelations = useMemo(() => {
    if (!selectedEntity) {
      return [];
    }
    return graphRelations.filter(
      (relation) => relation.from_id === selectedEntity.id || relation.to_id === selectedEntity.id
    );
  }, [graphRelations, selectedEntity]);

  const propertyCount = useMemo(
    () => graphEntities.reduce((count, entity) => count + (entity.properties?.length || 0), 0),
    [graphEntities]
  );

  return (
    <div className="relative flex min-h-0 flex-col overflow-hidden rounded-3xl border border-white/75 bg-[linear-gradient(180deg,_rgba(255,255,255,0.88)_0%,_rgba(245,249,255,0.82)_100%)] shadow-[0_30px_90px_-56px_rgba(15,23,42,0.5)] backdrop-blur">
      <div className="pointer-events-none absolute inset-x-8 top-0 h-24 rounded-b-[40px] bg-[radial-gradient(circle,_rgba(59,130,246,0.16),_transparent_70%)] blur-2xl" />

      <div className="relative z-10 border-b border-slate-100 px-5 py-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-[15px] font-semibold text-slate-900">采购领域图谱工作区</h3>
              <p className="mt-1 text-[11px] leading-5 text-slate-500">
              使用与建模编辑器同源的只读画布框架。点击节点即可查看本体属性或实例字段详情。
            </p>
          </div>
          <div className="inline-flex items-center gap-2 rounded-full border border-blue-100 bg-blue-50/80 px-3 py-1 text-[11px] text-blue-700">
            <Orbit className="h-3.5 w-3.5" />
            图谱回显
          </div>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-2">
          <div className="rounded-2xl border border-slate-200 bg-white/92 px-3 py-2.5 shadow-sm transition-transform duration-300 hover:-translate-y-0.5">
            <div className="flex items-center gap-2 text-[11px] text-slate-500">
              <DatabaseZap className="h-3.5 w-3.5 text-blue-500" />
              节点
            </div>
            <p className="mt-1 text-[18px] font-semibold tracking-tight text-slate-900">{graphEntities.length}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white/92 px-3 py-2.5 shadow-sm transition-transform duration-300 hover:-translate-y-0.5">
            <div className="flex items-center gap-2 text-[11px] text-slate-500">
              <Network className="h-3.5 w-3.5 text-sky-500" />
              关系
            </div>
            <p className="mt-1 text-[18px] font-semibold tracking-tight text-slate-900">{graphRelations.length}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white/92 px-3 py-2.5 shadow-sm transition-transform duration-300 hover:-translate-y-0.5">
            <div className="flex items-center gap-2 text-[11px] text-slate-500">
              <Tags className="h-3.5 w-3.5 text-amber-500" />
              属性
            </div>
            <p className="mt-1 text-[18px] font-semibold tracking-tight text-slate-900">{propertyCount}</p>
          </div>
        </div>
      </div>

      <div className="relative z-10 flex-1 overflow-y-auto px-5 py-5">
        <div className="rounded-[28px] border border-slate-200 bg-[linear-gradient(180deg,_rgba(248,250,252,0.98)_0%,_rgba(239,246,255,0.92)_100%)] p-4 shadow-[inset_0_1px_0_rgba(255,255,255,0.7)]">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <p className="text-[12px] font-medium text-slate-600">图谱视图</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {context.query ? `当前问题：${context.query}` : '当前对话未附带图查询问题。'}
                </p>
              </div>
            {(context.used_keywords || []).length > 0 ? (
              <div className="flex flex-wrap justify-end gap-1.5">
                {(context.used_keywords || []).slice(0, 4).map((keyword) => (
                  <span key={keyword} className="rounded-full border border-blue-100 bg-white px-2 py-0.5 text-[10px] text-blue-700">
                    {keyword}
                  </span>
                ))}
              </div>
            ) : (context.instance_overview?.top_instance_labels || []).length > 0 ? (
              <div className="flex flex-wrap justify-end gap-1.5">
                {(context.instance_overview?.top_instance_labels || []).slice(0, 4).map((item) => (
                  <span
                    key={`${item.label}-${item.count}`}
                    className="rounded-full border border-slate-200 bg-white px-2 py-0.5 text-[10px] text-slate-600"
                  >
                    {item.label || '实例'} {typeof item.count === 'number' ? `· ${item.count}` : ''}
                  </span>
                ))}
              </div>
            ) : null}
          </div>

          <div className="graph-workspace-shell rounded-[24px] border border-slate-200/80 bg-white/70 p-3">
              <AgentGraphCanvas
                entities={graphEntities}
                relations={graphRelations}
                selectedNodeId={effectiveSelectedNodeId}
                onSelectNode={setSelectedNodeId}
              />
          </div>
        </div>

        <div className="mt-4 rounded-2xl border border-slate-200 bg-white/96 p-4 shadow-sm">
          <p className="text-[12px] font-medium text-slate-600">快速定位</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {graphEntities.map((entity) => {
              const isActive = entity.id === selectedEntity?.id;
              return (
                <button
                  key={entity.id}
                  type="button"
                  onClick={() => setSelectedNodeId(entity.id)}
                  className={cn(
                    'rounded-full border px-3 py-1.5 text-[11px] font-medium transition-all duration-200',
                    isActive
                      ? 'graph-chip-active border-blue-300 bg-blue-50 text-blue-700 shadow-sm'
                      : 'border-slate-200 bg-slate-50 text-slate-600 hover:border-blue-200 hover:bg-blue-50/70 hover:text-slate-900'
                  )}
                >
                  {entity.name || entity.id}
                </button>
              );
            })}
          </div>
        </div>

        {selectedEntity ? (
          <div className="mt-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[16px] font-semibold tracking-tight text-slate-900">{selectedEntity.name || selectedEntity.id}</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {selectedEntity.instance_label || selectedEntity.entity_category || selectedEntity.type || '未分类'}
                </p>
              </div>
              <span className="selected-node-pill rounded-full bg-blue-50 px-2.5 py-1 text-[10px] font-medium text-blue-700">
                {selectedEntity.node_kind === 'instance' ? '业务实例' : '本体实体'}
              </span>
            </div>

            {selectedEntity.description ? (
              <p className="mt-3 rounded-xl bg-slate-50 px-3 py-2.5 text-[12px] leading-6 text-slate-600">
                {selectedEntity.description}
              </p>
            ) : null}

            <div className="mt-4">
              <p className="text-[12px] font-medium text-slate-700">属性详情</p>
              {(selectedEntity.properties || []).length > 0 ? (
                <div className="mt-3 space-y-2.5">
                  {(selectedEntity.properties || []).map((prop) => (
                    <div key={prop.id} className="rounded-xl border border-slate-200 bg-[linear-gradient(180deg,_rgba(248,250,252,0.95)_0%,_rgba(255,255,255,1)_100%)] px-3 py-2.5 transition-transform duration-200 hover:-translate-y-0.5">
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-[12px] font-semibold text-slate-900">{prop.name || prop.id}</p>
                        <span className="rounded-full border border-slate-200 bg-white px-2 py-0.5 text-[10px] text-slate-500">
                          {prop.data_type || 'string'}
                        </span>
                      </div>
                      {prop.value ? (
                        <p className="mt-1.5 break-all text-[11px] leading-5 text-slate-700">{prop.value}</p>
                      ) : null}
                      {prop.description ? (
                        <p className="mt-1.5 text-[11px] leading-5 text-slate-500">{prop.description}</p>
                      ) : null}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-[11px] text-slate-400">当前节点暂无属性或字段详情。</p>
              )}
            </div>

            <div className="mt-5">
              <p className="text-[12px] font-medium text-slate-700">关联关系</p>
              {selectedEntityRelations.length > 0 ? (
                <div className="mt-3 space-y-2">
                  {selectedEntityRelations.map((relation, index) => (
                    <div key={`${relation.from_id}-${relation.to_id}-${relation.relation}-${index}`} className="rounded-xl border border-slate-200 bg-white px-3 py-2 transition-transform duration-200 hover:-translate-y-0.5">
                      <p className="text-[11px] leading-5 text-slate-600">
                        {(relation.from_name || relation.from_id)}
                        <span className="mx-1 rounded-full bg-blue-50 px-2 py-0.5 text-[10px] text-blue-700">{relation.relation}</span>
                        {(relation.to_name || relation.to_id)}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-[11px] text-slate-400">当前节点暂无可展示的关联关系。</p>
              )}
            </div>
          </div>
        ) : null}
      </div>

      <style jsx>{`
        .graph-workspace-shell {
          animation: shellBreathe 6s ease-in-out infinite;
        }

        .graph-chip-active {
          animation: chipPulse 3.2s ease-in-out infinite;
        }

        .selected-node-pill {
          animation: pillGlow 4s ease-in-out infinite;
        }

        @keyframes shellBreathe {
          0%,
          100% {
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 18px 38px -28px rgba(15, 23, 42, 0.16);
          }
          50% {
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.92), 0 26px 48px -30px rgba(37, 99, 235, 0.18);
          }
        }

        @keyframes chipPulse {
          0%,
          100% {
            box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.12);
          }
          50% {
            box-shadow: 0 0 0 8px rgba(59, 130, 246, 0);
          }
        }

        @keyframes pillGlow {
          0%,
          100% {
            box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.08);
          }
          50% {
            box-shadow: 0 0 0 10px rgba(59, 130, 246, 0);
          }
        }
      `}</style>
    </div>
  );
});
