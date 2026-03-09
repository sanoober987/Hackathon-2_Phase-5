// Auth Types
export interface User {
  id: string;
  email: string;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

export interface SignInCredentials {
  email: string;
  password: string;
}

export interface SignUpCredentials {
  email: string;
  password: string;
  confirmPassword: string;
}

// Recurrence Rule
export interface RecurrenceRule {
  type: "daily" | "weekly" | "monthly" | "custom";
  interval: number;
  days_of_week?: number[];
  day_of_month?: number;
  active: boolean;
}

// Task Types — aligned with backend TaskResponse schema
export interface Task {
  id: string;
  title: string;
  description: string | null;
  completed: boolean;
  user_id: string;
  priority: string;
  due_date: string | null;
  is_overdue: boolean;
  tags: string[];
  recurrence_rule: RecurrenceRule | null;
  parent_task_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCreateData {
  title: string;
  description?: string;
  priority?: string;
  due_date?: string;
  tags?: string[];
  recurrence_rule?: RecurrenceRule;
}

export interface TaskUpdateData {
  title?: string;
  description?: string;
  completed?: boolean;
  priority?: string;
  due_date?: string;
  recurrence_rule?: RecurrenceRule;
}

// Backend returns paginated response
export interface TaskListResponse {
  tasks: Task[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TaskQueryParams {
  completed?: boolean;
  page?: number;
  page_size?: number;
  q?: string;
  priority?: string;
  tag?: string;
  sort_by?: string;
  sort_order?: string;
}

// Tasks State (for useTasks hook)
export interface TasksState {
  items: Task[];
  total: number;
  isLoading: boolean;
  error: string | null;
  filter: {
    isCompleted: boolean | null;
  };
  pagination: {
    page: number;
    page_size: number;
    total_pages: number;
  };
}

// API Error Types
export interface ErrorResponse {
  detail: string;
  error_code: string | null;
  timestamp: string;
}

// Form Types
export interface TaskFormData {
  title: string;
  description: string;
  priority: string;
  due_date: string;
  tags: string;
  recurrence_type: string;
  recurrence_interval: number;
}

// Reminder Types
export interface Reminder {
  id: string;
  task_id: string;
  offset_minutes: number;
  trigger_at: string;
  fired: boolean;
  created_at: string;
}

export interface ReminderListResponse {
  reminders: Reminder[];
}

// Tag Types
export interface TagListItem {
  name: string;
  task_count: number;
}

export interface TagListResponse {
  tags: TagListItem[];
  total: number;
}

// Toast Types
export type ToastType = 'success' | 'error' | 'info' | 'warning';

export interface Toast {
  id: string;
  message: string;
  type: ToastType;
  duration?: number;
}

// Chat Types
export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
}

export interface ToolCallRecord {
  tool: string;
  arguments: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
}

export interface ChatResponse {
  reply: string;
  tool_calls: ToolCallRecord[];
  conversation_id: string;
}
