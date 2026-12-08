import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { GanttChart } from "./GanttChart";
import { setComponentValue, setFrameHeight, useStreamlitRender } from "./streamlit";
import type {
  GanttArgs,
  GanttChangeEvent,
  GanttComponentValue,
  GanttLabels,
  GanttTask,
} from "./types";

const DEFAULT_LABELS_PT: GanttLabels = {
  task_header: "Tarefa",
  period_header: "Período",
  today: "Hoje",
  day: "Dia",
  week: "Semana",
  month: "Mês",
  editable_badge: "Drag & Drop ativo — arraste os blocos ou as bordas",
  readonly_badge: "Modo somente leitura",
  empty_state: "Nenhuma tarefa configurada.",
  resize_start_title: "Arraste para alterar a data de início",
  resize_end_title: "Arraste para alterar a data de término",
  duration_suffix: "d",
};

const FALLBACK_ARGS: GanttArgs = {
  tasks: [],
  input_signature: "",
  draggable: true,
  view_mode: "day",
  show_progress: false,
  show_today: true,
  show_toolbar: true,
  show_dates_in_sidebar: true,
  sidebar_width: 250,
  locale: "pt-BR",
  row_height: 46,
  height: null,
  color_palette: null,
  labels: null,
};

export const App: React.FC = () => {
  const renderData = useStreamlitRender<GanttArgs>();
  const args = renderData?.args ?? FALLBACK_ARGS;
  const theme = renderData?.theme;
  const disabled = renderData?.disabled ?? false;

  const [localTasks, setLocalTasks] = useState<GanttTask[]>(args.tasks ?? []);
  const lastInputSignatureRef = useRef<string>("");
  const currentInputSignatureRef = useRef<string>(args.input_signature ?? "");
  const rootRef = useRef<HTMLDivElement | null>(null);

  // Sync local state ONLY when Python sends a genuinely different input dataset
  // (preserves user drags in simple stateless Streamlit apps that pass the same df!)
  useEffect(() => {
    const incomingSignature = args.input_signature ?? JSON.stringify(args.tasks ?? []);
    currentInputSignatureRef.current = incomingSignature;

    if (incomingSignature !== lastInputSignatureRef.current) {
      lastInputSignatureRef.current = incomingSignature;
      setLocalTasks(args.tasks ?? []);
    }
  }, [args.tasks, args.input_signature]);

  // Apply Streamlit theme variables dynamically
  useEffect(() => {
    if (!theme) return;
    const root = document.documentElement;
    const isDark = theme.base === "dark";

    if (theme.backgroundColor) root.style.setProperty("--gantt-bg", theme.backgroundColor);
    if (theme.secondaryBackgroundColor) {
      root.style.setProperty("--gantt-bg-secondary", theme.secondaryBackgroundColor);
    }
    if (theme.textColor) root.style.setProperty("--gantt-text", theme.textColor);
    if (theme.primaryColor) root.style.setProperty("--gantt-primary", theme.primaryColor);
    if (theme.font) root.style.setProperty("--gantt-font", theme.font);

    root.style.setProperty(
      "--gantt-text-muted",
      isDark ? "rgba(250, 250, 250, 0.65)" : "#64748b"
    );
    root.style.setProperty(
      "--gantt-border",
      isDark ? "rgba(250, 250, 250, 0.14)" : "#e2e8f0"
    );
    root.style.setProperty(
      "--gantt-grid-line",
      isDark ? "rgba(250, 250, 250, 0.08)" : "rgba(148, 163, 184, 0.22)"
    );
    root.style.setProperty(
      "--gantt-weekend-bg",
      isDark ? "rgba(255, 255, 255, 0.04)" : "rgba(148, 163, 184, 0.1)"
    );
    root.style.setProperty(
      "--gantt-row-hover",
      isDark ? "rgba(255, 255, 255, 0.04)" : "rgba(59, 130, 246, 0.05)"
    );
  }, [theme]);

  // Keep Streamlit iframe height synced with rendered content
  useEffect(() => {
    const el = rootRef.current;
    if (!el) return;

    const updateHeight = () => {
      if (typeof args.height === "number" && args.height > 0) {
        setFrameHeight(args.height);
      } else {
        setFrameHeight(el.scrollHeight + 4);
      }
    };

    updateHeight();

    const observer = new ResizeObserver(() => {
      updateHeight();
    });
    observer.observe(el);

    return () => observer.disconnect();
  }, [args.height, localTasks.length, args.show_toolbar, args.row_height]);

  const mergedLabels = useMemo<GanttLabels>(
    () => ({
      ...DEFAULT_LABELS_PT,
      ...(args.labels ?? {}),
    }),
    [args.labels]
  );

  const handleTasksChange = useCallback(
    (updatedTasks: GanttTask[], change: GanttChangeEvent) => {
      setLocalTasks(updatedTasks);

      const payload: GanttComponentValue = {
        tasks: updatedTasks,
        last_change: change,
        event_id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        input_signature: currentInputSignatureRef.current,
      };
      setComponentValue(payload);
    },
    []
  );

  const toolbarHeight = args.show_toolbar === false ? 0 : 52;
  const maxBodyHeight =
    typeof args.height === "number" && args.height > toolbarHeight + 40
      ? args.height - toolbarHeight
      : null;

  return (
    <div ref={rootRef} style={{ width: "100%" }}>
      <GanttChart
        tasks={localTasks}
        draggable={args.draggable ?? true}
        disabled={disabled}
        initialViewMode={args.view_mode ?? "day"}
        showProgress={args.show_progress ?? false}
        showToday={args.show_today ?? true}
        showToolbar={args.show_toolbar ?? true}
        showDatesInSidebar={args.show_dates_in_sidebar ?? true}
        sidebarWidth={args.sidebar_width ?? 250}
        locale={args.locale ?? "pt-BR"}
        rowHeight={args.row_height ?? 46}
        maxBodyHeight={maxBodyHeight}
        colorPalette={args.color_palette ?? null}
        labels={mergedLabels}
        onTasksChange={handleTasksChange}
      />
    </div>
  );
};
