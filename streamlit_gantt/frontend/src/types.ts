export type ViewMode = "day" | "week" | "month";

export interface GanttTask {
  id: string;
  name: string;
  start: string; // YYYY-MM-DD
  end: string; // YYYY-MM-DD (inclusive)
  progress?: number; // 0 to 100
  color?: string;
  group?: string;
  assignee?: string;
}

export interface GanttChangeEvent {
  task_id: string;
  task_name: string;
  action: "move" | "resize-start" | "resize-end";
  old_start: string;
  old_end: string;
  new_start: string;
  new_end: string;
}

export interface GanttComponentValue {
  tasks: GanttTask[];
  last_change: GanttChangeEvent;
  event_id: string;
}

export interface GanttArgs {
  tasks: GanttTask[];
  draggable: boolean;
  view_mode: ViewMode;
  show_progress: boolean;
  show_today: boolean;
  locale: string;
  row_height: number;
  height?: number | null;
}

export interface StreamlitTheme {
  base?: "light" | "dark";
  primaryColor?: string;
  backgroundColor?: string;
  secondaryBackgroundColor?: string;
  textColor?: string;
  font?: string;
}
