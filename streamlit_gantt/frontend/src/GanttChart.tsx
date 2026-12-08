import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  addDays,
  diffDays,
  formatDate,
  formatDisplayDate,
  formatMonthYear,
  formatWeekdayInitial,
  getDurationDays,
  getTodayUTC,
  isWeekend,
  parseDate,
} from "./dateUtils";
import type { GanttChangeEvent, GanttLabels, GanttTask, ViewMode } from "./types";
import "./GanttChart.css";

const DEFAULT_COLORS = [
  "#3b82f6",
  "#10b981",
  "#8b5cf6",
  "#f59e0b",
  "#ef4444",
  "#06b6d4",
  "#ec4899",
  "#6366f1",
];

const PX_PER_DAY: Record<ViewMode, number> = {
  day: 38,
  week: 18,
  month: 9,
};

interface DragState {
  taskId: string;
  taskName: string;
  action: "move" | "resize-start" | "resize-end";
  startClientX: number;
  origStart: string;
  origEnd: string;
  currentStart: string;
  currentEnd: string;
}

interface GanttChartProps {
  tasks: GanttTask[];
  draggable: boolean;
  disabled: boolean;
  initialViewMode: ViewMode;
  showProgress: boolean;
  showToday: boolean;
  showToolbar: boolean;
  showDatesInSidebar: boolean;
  sidebarWidth: number;
  locale: string;
  rowHeight: number;
  maxBodyHeight?: number | null;
  colorPalette?: string[] | null;
  labels: GanttLabels;
  onTasksChange: (tasks: GanttTask[], change: GanttChangeEvent) => void;
}

interface MonthSpan {
  key: string;
  label: string;
  startIndex: number;
  dayCount: number;
}

interface WeekSpan {
  key: string;
  label: string;
  startIndex: number;
  dayCount: number;
}

export const GanttChart: React.FC<GanttChartProps> = ({
  tasks,
  draggable,
  disabled,
  initialViewMode,
  showProgress,
  showToday,
  showToolbar,
  showDatesInSidebar,
  sidebarWidth,
  locale,
  rowHeight,
  maxBodyHeight,
  colorPalette,
  labels,
  onTasksChange,
}) => {
  const [viewMode, setViewMode] = useState<ViewMode>(initialViewMode);
  const [dragState, setDragState] = useState<DragState | null>(null);
  const [hoveredTaskId, setHoveredTaskId] = useState<string | null>(null);

  const dragRef = useRef<DragState | null>(null);
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);
  const hasAutoScrolledRef = useRef(false);

  // Sync viewMode if prop changes from Streamlit controls
  useEffect(() => {
    setViewMode(initialViewMode);
  }, [initialViewMode]);

  const canDrag = draggable && !disabled;
  const pxPerDay = PX_PER_DAY[viewMode];
  const today = useMemo(() => getTodayUTC(), []);
  const palette = useMemo(
    () => (colorPalette && colorPalette.length > 0 ? colorPalette : DEFAULT_COLORS),
    [colorPalette]
  );

  // Compute timeline date bounds with comfortable padding
  const { timelineStart, totalDays } = useMemo(() => {
    if (tasks.length === 0) {
      const start = addDays(today, -7);
      return { timelineStart: start, totalDays: 35 };
    }

    let minDate = parseDate(tasks[0].start);
    let maxDate = parseDate(tasks[0].end);

    for (const task of tasks) {
      const s = parseDate(task.start);
      const e = parseDate(task.end);
      if (s < minDate) minDate = s;
      if (e > maxDate) maxDate = e;
    }

    const padBefore = viewMode === "day" ? 7 : viewMode === "week" ? 14 : 21;
    const padAfter = viewMode === "day" ? 14 : viewMode === "week" ? 28 : 45;

    const start = addDays(minDate, -padBefore);
    const end = addDays(maxDate, padAfter);
    const minSpan = viewMode === "day" ? 30 : viewMode === "week" ? 60 : 90;
    const computedDays = Math.max(diffDays(start, end) + 1, minSpan);

    return { timelineStart: start, totalDays: computedDays };
  }, [tasks, viewMode, today]);

  const timelineWidth = totalDays * pxPerDay;

  // Build array of Date objects for every day in timeline
  const days = useMemo(() => {
    const arr: Date[] = [];
    for (let i = 0; i < totalDays; i++) {
      arr.push(addDays(timelineStart, i));
    }
    return arr;
  }, [timelineStart, totalDays]);

  // Top header tier: Month spans
  const monthSpans = useMemo<MonthSpan[]>(() => {
    const spans: MonthSpan[] = [];
    let currentKey = "";
    days.forEach((day, index) => {
      const key = `${day.getUTCFullYear()}-${day.getUTCMonth()}`;
      if (key !== currentKey) {
        spans.push({
          key,
          label: formatMonthYear(day, locale),
          startIndex: index,
          dayCount: 1,
        });
        currentKey = key;
      } else {
        spans[spans.length - 1].dayCount += 1;
      }
    });
    return spans;
  }, [days, locale]);

  // Week spans (used for week/month header)
  const weekSpans = useMemo<WeekSpan[]>(() => {
    const spans: WeekSpan[] = [];
    days.forEach((day, index) => {
      const isMonday = day.getUTCDay() === 1;
      if (index === 0 || isMonday) {
        const label = formatDisplayDate(formatDate(day), locale);
        spans.push({
          key: `w-${index}`,
          label,
          startIndex: index,
          dayCount: 1,
        });
      } else {
        spans[spans.length - 1].dayCount += 1;
      }
    });
    return spans;
  }, [days, locale]);

  // Consistent color lookup per group or index
  const groupColors = useMemo(() => {
    const map = new Map<string, string>();
    let colorIdx = 0;
    for (const t of tasks) {
      if (t.group && !map.has(t.group)) {
        map.set(t.group, t.color || palette[colorIdx % palette.length]);
        colorIdx += 1;
      }
    }
    return map;
  }, [tasks, palette]);

  const getTaskColor = useCallback(
    (task: GanttTask, index: number): string => {
      if (task.color && task.color.trim().length > 0) return task.color;
      if (task.group && groupColors.has(task.group)) {
        return groupColors.get(task.group)!;
      }
      return palette[index % palette.length];
    },
    [groupColors, palette]
  );

  // Today marker offset
  const todayIndex = diffDays(timelineStart, today);
  const showTodayLine = showToday && todayIndex >= 0 && todayIndex < totalDays;

  // Scroll to first task or today on initial render
  const scrollToDate = useCallback(
    (targetDate: Date) => {
      const container = scrollContainerRef.current;
      if (!container) return;
      const offsetDays = diffDays(timelineStart, targetDate);
      const targetX = Math.max(0, offsetDays * pxPerDay - 80);
      container.scrollTo({ left: targetX, behavior: "smooth" });
    },
    [timelineStart, pxPerDay]
  );

  useEffect(() => {
    if (!hasAutoScrolledRef.current && tasks.length > 0 && scrollContainerRef.current) {
      hasAutoScrolledRef.current = true;
      let earliest = parseDate(tasks[0].start);
      for (const t of tasks) {
        const s = parseDate(t.start);
        if (s < earliest) earliest = s;
      }
      const offsetDays = diffDays(timelineStart, earliest);
      scrollContainerRef.current.scrollLeft = Math.max(0, offsetDays * pxPerDay - 48);
    }
  }, [tasks, timelineStart, pxPerDay]);

  // Pointer drag / resize logic
  const startInteraction = useCallback(
    (
      e: React.PointerEvent,
      task: GanttTask,
      action: "move" | "resize-start" | "resize-end"
    ) => {
      if (!canDrag) return;
      if (e.button !== 0) return;

      e.preventDefault();
      e.stopPropagation();

      const initial: DragState = {
        taskId: task.id,
        taskName: task.name,
        action,
        startClientX: e.clientX,
        origStart: task.start,
        origEnd: task.end,
        currentStart: task.start,
        currentEnd: task.end,
      };

      dragRef.current = initial;
      setDragState(initial);

      const prevCursor = document.body.style.cursor;
      const prevSelect = document.body.style.userSelect;
      document.body.style.cursor = action === "move" ? "grabbing" : "ew-resize";
      document.body.style.userSelect = "none";

      const handlePointerMove = (moveEvent: PointerEvent) => {
        const current = dragRef.current;
        if (!current) return;

        const deltaPx = moveEvent.clientX - current.startClientX;
        const deltaDays = Math.round(deltaPx / pxPerDay);

        const origStartDate = parseDate(current.origStart);
        const origEndDate = parseDate(current.origEnd);

        let nextStartDate = origStartDate;
        let nextEndDate = origEndDate;

        if (current.action === "move") {
          nextStartDate = addDays(origStartDate, deltaDays);
          nextEndDate = addDays(origEndDate, deltaDays);
        } else if (current.action === "resize-start") {
          const candidate = addDays(origStartDate, deltaDays);
          nextStartDate = candidate > origEndDate ? origEndDate : candidate;
        } else if (current.action === "resize-end") {
          const candidate = addDays(origEndDate, deltaDays);
          nextEndDate = candidate < origStartDate ? origStartDate : candidate;
        }

        const nextStart = formatDate(nextStartDate);
        const nextEnd = formatDate(nextEndDate);

        if (nextStart !== current.currentStart || nextEnd !== current.currentEnd) {
          const updated: DragState = {
            ...current,
            currentStart: nextStart,
            currentEnd: nextEnd,
          };
          dragRef.current = updated;
          setDragState(updated);
        }
      };

      const handlePointerUp = () => {
        window.removeEventListener("pointermove", handlePointerMove);
        window.removeEventListener("pointerup", handlePointerUp);
        window.removeEventListener("pointercancel", handlePointerUp);

        document.body.style.cursor = prevCursor;
        document.body.style.userSelect = prevSelect;

        const finalState = dragRef.current;
        dragRef.current = null;
        setDragState(null);

        if (!finalState) return;
        if (
          finalState.currentStart === finalState.origStart &&
          finalState.currentEnd === finalState.origEnd
        ) {
          return;
        }

        const updatedTasks = tasks.map((item) =>
          item.id === finalState.taskId
            ? {
                ...item,
                start: finalState.currentStart,
                end: finalState.currentEnd,
              }
            : item
        );

        onTasksChange(updatedTasks, {
          task_id: finalState.taskId,
          task_name: finalState.taskName,
          action: finalState.action,
          old_start: finalState.origStart,
          old_end: finalState.origEnd,
          new_start: finalState.currentStart,
          new_end: finalState.currentEnd,
        });
      };

      window.addEventListener("pointermove", handlePointerMove);
      window.addEventListener("pointerup", handlePointerUp);
      window.addEventListener("pointercancel", handlePointerUp);
    },
    [canDrag, pxPerDay, tasks, onTasksChange]
  );

  const wrapperStyle = {
    "--gantt-sidebar-width": `${sidebarWidth}px`,
  } as React.CSSProperties;

  // Empty state
  if (tasks.length === 0) {
    return (
      <div className="gantt-wrapper gantt-empty" style={wrapperStyle}>
        <p>{labels.empty_state}</p>
      </div>
    );
  }

  const modeLabels: Record<ViewMode, string> = {
    day: labels.day,
    week: labels.week,
    month: labels.month,
  };

  return (
    <div className="gantt-wrapper" style={wrapperStyle}>
      {/* Top Toolbar */}
      {showToolbar && (
        <div className="gantt-toolbar">
          <div className="gantt-toolbar-left">
            <span className={`gantt-mode-badge ${canDrag ? "editable" : "readonly"}`}>
              <span className="gantt-mode-dot" />
              {canDrag ? labels.editable_badge : labels.readonly_badge}
            </span>
          </div>

          <div className="gantt-toolbar-right">
            {showToday && (
              <button
                type="button"
                className="gantt-btn"
                onClick={() => scrollToDate(today)}
                title={labels.today}
              >
                {labels.today}
              </button>
            )}
            <div className="gantt-segmented" role="group" aria-label="Zoom">
              {(["day", "week", "month"] as ViewMode[]).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  className={`gantt-seg-btn ${viewMode === mode ? "active" : ""}`}
                  onClick={() => setViewMode(mode)}
                >
                  {modeLabels[mode]}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Scrollable Unified Grid */}
      <div
        ref={scrollContainerRef}
        className="gantt-scroll-container"
        style={maxBodyHeight ? { maxHeight: `${maxBodyHeight}px` } : undefined}
      >
        <div
          className="gantt-canvas"
          style={{ width: `${sidebarWidth + timelineWidth}px` }}
        >
          {/* Sticky Header */}
          <div className="gantt-header">
            <div className="gantt-header-sidebar" style={{ width: `${sidebarWidth}px` }}>
              <span className="gantt-header-title">{labels.task_header}</span>
              {showDatesInSidebar && (
                <span className="gantt-header-subtitle">{labels.period_header}</span>
              )}
            </div>

            <div className="gantt-header-timeline" style={{ width: `${timelineWidth}px` }}>
              {/* Tier 1: Months */}
              <div className="gantt-months-row">
                {monthSpans.map((span) => (
                  <div
                    key={span.key}
                    className="gantt-month-cell"
                    style={{ width: `${span.dayCount * pxPerDay}px` }}
                  >
                    <span className="gantt-month-label">{span.label}</span>
                  </div>
                ))}
              </div>

              {/* Tier 2: Days or Weeks */}
              <div className="gantt-subheaders-row">
                {viewMode === "day"
                  ? days.map((day, idx) => {
                      const weekend = isWeekend(day);
                      const isTodayCell = idx === todayIndex;
                      return (
                        <div
                          key={idx}
                          className={`gantt-day-cell ${weekend ? "weekend" : ""} ${
                            isTodayCell ? "today" : ""
                          }`}
                          style={{ width: `${pxPerDay}px` }}
                        >
                          <span className="gantt-weekday">
                            {formatWeekdayInitial(day, locale)}
                          </span>
                          <span className="gantt-daynum">{day.getUTCDate()}</span>
                        </div>
                      );
                    })
                  : weekSpans.map((span) => (
                      <div
                        key={span.key}
                        className="gantt-week-cell"
                        style={{ width: `${span.dayCount * pxPerDay}px` }}
                      >
                        {span.dayCount * pxPerDay >= 36 ? span.label : ""}
                      </div>
                    ))}
              </div>
            </div>
          </div>

          {/* Task Rows + Grid Background */}
          <div className="gantt-body">
            {tasks.map((task, idx) => {
              const isDraggingThis = dragState?.taskId === task.id;
              const effectiveStart = isDraggingThis ? dragState.currentStart : task.start;
              const effectiveEnd = isDraggingThis ? dragState.currentEnd : task.end;

              const startOffsetDays = diffDays(timelineStart, parseDate(effectiveStart));
              const durationDays = getDurationDays(effectiveStart, effectiveEnd);

              const barLeft = startOffsetDays * pxPerDay;
              const barWidth = Math.max(pxPerDay, durationDays * pxPerDay);
              const color = getTaskColor(task, idx);
              const hasProgress = typeof task.progress === "number";
              const progress = hasProgress
                ? Math.max(0, Math.min(100, task.progress!))
                : 0;
              const labelInside = barWidth >= 88;
              const showMetaRow = showDatesInSidebar || Boolean(task.group);

              return (
                <div
                  key={task.id}
                  className={`gantt-row ${hoveredTaskId === task.id ? "hovered" : ""} ${
                    isDraggingThis ? "dragging-row" : ""
                  }`}
                  style={{ height: `${rowHeight}px` }}
                  onMouseEnter={() => setHoveredTaskId(task.id)}
                  onMouseLeave={() => setHoveredTaskId(null)}
                >
                  {/* Sticky Task Sidebar Cell */}
                  <div
                    className="gantt-row-sidebar"
                    style={{ width: `${sidebarWidth}px` }}
                  >
                    <div className="gantt-task-main">
                      <span
                        className="gantt-color-dot"
                        style={{ backgroundColor: color }}
                      />
                      <span className="gantt-task-name" title={task.name}>
                        {task.name}
                      </span>
                    </div>
                    {showMetaRow && (
                      <div className="gantt-task-meta">
                        {task.group && <span className="gantt-group-pill">{task.group}</span>}
                        {showDatesInSidebar && (
                          <>
                            <span className="gantt-dates-text">
                              {formatDisplayDate(effectiveStart, locale)}–
                              {formatDisplayDate(effectiveEnd, locale)}
                            </span>
                            <span className="gantt-duration-pill">
                              {durationDays}
                              {labels.duration_suffix}
                            </span>
                          </>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Timeline Row Area */}
                  <div
                    className="gantt-row-timeline"
                    style={{ width: `${timelineWidth}px` }}
                  >
                    {/* Grid Columns (weekends & vertical lines) */}
                    {viewMode === "day"
                      ? days.map((day, dIdx) => (
                          <div
                            key={dIdx}
                            className={`gantt-grid-col ${
                              isWeekend(day) ? "weekend" : ""
                            }`}
                            style={{
                              left: `${dIdx * pxPerDay}px`,
                              width: `${pxPerDay}px`,
                            }}
                          />
                        ))
                      : weekSpans.map((span) => (
                          <div
                            key={span.key}
                            className="gantt-grid-col week-col"
                            style={{
                              left: `${span.startIndex * pxPerDay}px`,
                              width: `${span.dayCount * pxPerDay}px`,
                            }}
                          />
                        ))}

                    {/* Today vertical line */}
                    {showTodayLine && (
                      <div
                        className="gantt-today-line"
                        style={{ left: `${(todayIndex + 0.5) * pxPerDay}px` }}
                      />
                    )}

                    {/* Task Bar */}
                    <div
                      className={`gantt-bar ${canDrag ? "draggable" : ""} ${
                        isDraggingThis ? "is-dragging" : ""
                      }`}
                      style={{
                        left: `${barLeft + 2}px`,
                        width: `${Math.max(12, barWidth - 4)}px`,
                        height: `${Math.max(22, rowHeight - 16)}px`,
                        backgroundColor: color,
                      }}
                      onPointerDown={(e) => startInteraction(e, task, "move")}
                      title={`${task.name} (${formatDisplayDate(
                        effectiveStart,
                        locale
                      )} → ${formatDisplayDate(effectiveEnd, locale)}, ${durationDays}${
                        labels.duration_suffix
                      })`}
                    >
                      {/* Progress Fill */}
                      {showProgress && hasProgress && progress > 0 && (
                        <div
                          className="gantt-bar-progress"
                          style={{ width: `${progress}%` }}
                        />
                      )}

                      {/* Left Resize Handle */}
                      {canDrag && (
                        <div
                          className="gantt-resize-handle left"
                          onPointerDown={(e) => startInteraction(e, task, "resize-start")}
                          title={labels.resize_start_title}
                        >
                          <span className="gantt-handle-grip" />
                        </div>
                      )}

                      {/* Bar Label (inside) */}
                      {labelInside && (
                        <span className="gantt-bar-label">
                          {task.name}
                          {showProgress && hasProgress && progress > 0
                            ? ` (${progress}%)`
                            : ""}
                        </span>
                      )}

                      {/* Right Resize Handle */}
                      {canDrag && (
                        <div
                          className="gantt-resize-handle right"
                          onPointerDown={(e) => startInteraction(e, task, "resize-end")}
                          title={labels.resize_end_title}
                        >
                          <span className="gantt-handle-grip" />
                        </div>
                      )}

                      {/* Live Drag Tooltip */}
                      {isDraggingThis && (
                        <div className="gantt-drag-tooltip">
                          {formatDisplayDate(effectiveStart, locale)} →{" "}
                          {formatDisplayDate(effectiveEnd, locale)} ({durationDays}
                          {labels.duration_suffix})
                        </div>
                      )}
                    </div>

                    {/* External Bar Label when bar is narrow */}
                    {!labelInside && (
                      <span
                        className="gantt-bar-label-outside"
                        style={{ left: `${barLeft + barWidth + 6}px` }}
                      >
                        {task.name}
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
