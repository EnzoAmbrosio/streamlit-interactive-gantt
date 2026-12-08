export type ViewMode = "day" | "week" | "month";

export interface GanttTask {
  id: string;
  name: string;
  start: string; // YYYY-MM-DD
  end: string; // YYYY-MM-DD (inclusive)
  progress?: number; // 0 to 100
  color?: string;
  group?: string;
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
  input_signature: string;
}

export interface GanttLabels {
  task_header: string;
  period_header: string;
  today: string;
  day: string;
  week: string;
  month: string;
  editable_badge: string;
  readonly_badge: string;
  empty_state: string;
  resize_start_title: string;
  resize_end_title: string;
  duration_suffix: string;
}

export interface GanttArgs {
  tasks: GanttTask[];
  input_signature: string;
  draggable: boolean;
  view_mode: ViewMode;
  show_progress: boolean;
  show_today: boolean;
  show_toolbar: boolean;
  show_dates_in_sidebar: boolean;
  sidebar_width: number;
  locale: string;
  row_height: number;
  height?: number | null;
  color_palette?: string[] | null;
  labels?: Partial<GanttLabels> | null;
}

export interface StreamlitTheme {
  base?: "light" | "dark";
  primaryColor?: string;
  backgroundColor?: string;
  secondaryBackgroundColor?: string;
  textColor?: string;
  font?: string;
}
