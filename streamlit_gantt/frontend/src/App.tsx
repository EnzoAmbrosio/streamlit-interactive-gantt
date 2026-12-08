import React, { useCallback, useEffect, useRef, useState } from "react";
import { GanttChart } from "./GanttChart";
import { setComponentValue, setFrameHeight, useStreamlitRender } from "./streamlit";
import type { GanttArgs, GanttChangeEvent, GanttComponentValue, GanttTask } from "./types";

const FALLBACK_ARGS: GanttArgs = {
  tasks: [],
  draggable: true,
  view_mode: "day",
  show_progress: true,
  show_today: true,
  locale: "pt-BR",
  row_height: 46,
  height: null,
};

export const App: React.FC = () => {
  const renderData = useStreamlitRender<GanttArgs>();
  const args = renderData?.args ?? FALLBACK_ARGS;
  const theme = renderData?.theme;
  const disabled = renderData?.disabled ?? false;

  const [localTasks, setLocalTasks] = useState<GanttTask[]>(args.tasks ?? []);
  const lastPropsSignatureRef = useRef<string>("");
  const rootRef = useRef<HTMLDivElement | null>(null);

  // Sync local state whenever Streamlit sends a new tasks list
  useEffect(() => {
    const incoming = args.tasks ?? [];
    const signature = JSON.stringify(incoming);
    if (signature !== lastPropsSignatureRef.current) {
      lastPropsSignatureRef.current = signature;
      setLocalTasks(incoming);
    }
  }, [args.tasks]);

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
  }, [args.height, localTasks.length]);

  const handleTasksChange = useCallback(
    (updatedTasks: GanttTask[], change: GanttChangeEvent) => {
      setLocalTasks(updatedTasks);
      lastPropsSignatureRef.current = JSON.stringify(updatedTasks);

      const payload: GanttComponentValue = {
        tasks: updatedTasks,
        last_change: change,
        event_id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      };
      setComponentValue(payload);
    },
    []
  );

  // When explicit height is given, cap the inner scroll area so toolbar stays visible
  const maxBodyHeight =
    typeof args.height === "number" && args.height > 80 ? args.height - 52 : null;

  return (
    <div ref={rootRef} style={{ width: "100%" }}>
      <GanttChart
        tasks={localTasks}
        draggable={args.draggable ?? true}
        disabled={disabled}
        initialViewMode={args.view_mode ?? "day"}
        showProgress={args.show_progress ?? true}
        showToday={args.show_today ?? true}
        locale={args.locale ?? "pt-BR"}
        rowHeight={args.row_height ?? 46}
        maxBodyHeight={maxBodyHeight}
        onTasksChange={handleTasksChange}
      />
    </div>
  );
};
