"use client";

import { useState, useCallback } from "react";
import { useTasks } from "@/hooks/useTasks";
import { TaskList } from "@/components/tasks/TaskList";
import { TaskForm } from "@/components/tasks/TaskForm";
import { TaskFilter } from "@/components/tasks/TaskFilter";
import { DeleteConfirm } from "@/components/tasks/DeleteConfirm";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { AuthGuard } from "@/components/auth/AuthGuard";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { useAuth } from "@/hooks/useAuth";
import type { Task, TaskFormData, TaskCreateData } from "@/types";

function DashboardContent() {
  const {
    items: tasks,
    total,
    isLoading,
    error,
    filter,
    fetchTasks,
    createTask,
    updateTask,
    deleteTask,
    toggleComplete,
    setFilter,
  } = useTasks();

  const { user } = useAuth();

  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [deletingTask, setDeletingTask] = useState<Task | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const formDataToCreateData = (data: TaskFormData): TaskCreateData => {
    const createData: TaskCreateData = {
      title: data.title,
      description: data.description || undefined,
      priority: data.priority || "medium",
    };
    if (data.due_date) {
      createData.due_date = new Date(data.due_date).toISOString();
    }
    if (data.tags) {
      createData.tags = data.tags.split(",").map((t) => t.trim()).filter(Boolean);
    }
    if (data.recurrence_type) {
      createData.recurrence_rule = {
        type: data.recurrence_type as "daily" | "weekly" | "monthly" | "custom",
        interval: data.recurrence_interval || 1,
        active: true,
      };
    }
    return createData;
  };

  const handleCreate = useCallback(async (data: TaskFormData) => {
    setIsSubmitting(true);
    try {
      await createTask(formDataToCreateData(data));
      setIsCreateModalOpen(false);
    } finally {
      setIsSubmitting(false);
    }
  }, [createTask]);

  const handleEdit = useCallback(async (data: TaskFormData) => {
    if (!editingTask) return;
    setIsSubmitting(true);
    try {
      const updateData: any = {
        title: data.title,
        description: data.description || undefined,
        priority: data.priority || "medium",
      };
      if (data.due_date) {
        updateData.due_date = new Date(data.due_date).toISOString();
      }
      if (data.recurrence_type) {
        updateData.recurrence_rule = {
          type: data.recurrence_type,
          interval: data.recurrence_interval || 1,
          active: true,
        };
      }
      await updateTask(editingTask.id, updateData);
      setEditingTask(null);
    } finally {
      setIsSubmitting(false);
    }
  }, [editingTask, updateTask]);

  const handleDelete = useCallback(async () => {
    if (!deletingTask) return;
    setIsSubmitting(true);
    try {
      await deleteTask(deletingTask.id);
      setDeletingTask(null);
    } finally {
      setIsSubmitting(false);
    }
  }, [deletingTask, deleteTask]);

  const handleToggleComplete = useCallback(async (id: string) => {
    await toggleComplete(id);
  }, [toggleComplete]);

  const completedCount = tasks.filter((t) => t.completed).length;
  const activeCount = tasks.filter((t) => !t.completed).length;

  return (
    <main className="flex flex-col gap-6 lg:grid lg:grid-cols-[1fr_380px] lg:gap-8 lg:items-start">
      <div className="space-y-5">
        {/* Header */}
        <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">
              My Tasks
            </h1>
            <div className="flex items-center gap-3 mt-1">
              <span className="text-sm text-zinc-500">{total} total</span>
              <span className="text-xs text-zinc-300 dark:text-zinc-600">|</span>
              <span className="text-sm text-green-600">{completedCount} done</span>
              <span className="text-xs text-zinc-300 dark:text-zinc-600">|</span>
              <span className="text-sm text-blue-600">{activeCount} active</span>
            </div>
          </div>

          <Button
            onClick={() => setIsCreateModalOpen(true)}
            className="shadow-lg shadow-blue-500/20"
          >
            <svg className="h-4 w-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            New Task
          </Button>
        </header>

        {/* Filter */}
        <TaskFilter
          currentFilter={filter.isCompleted}
          onFilterChange={setFilter}
        />

        {/* Task List */}
        <TaskList
          tasks={tasks}
          isLoading={isLoading}
          error={error}
          onToggleComplete={handleToggleComplete}
          onEdit={setEditingTask}
          onDelete={setDeletingTask}
          onRetry={fetchTasks}
        />

        {/* Create Modal */}
        <Modal
          isOpen={isCreateModalOpen}
          onClose={() => setIsCreateModalOpen(false)}
          title="Create Task"
          size="lg"
        >
          <TaskForm
            onSubmit={handleCreate}
            onCancel={() => setIsCreateModalOpen(false)}
            isSubmitting={isSubmitting}
          />
        </Modal>

        {/* Edit Modal */}
        <Modal
          isOpen={!!editingTask}
          onClose={() => setEditingTask(null)}
          title="Edit Task"
          size="lg"
        >
          {editingTask && (
            <TaskForm
              initialData={{
                title: editingTask.title,
                description: editingTask.description || "",
                priority: editingTask.priority || "medium",
                due_date: editingTask.due_date
                  ? new Date(editingTask.due_date).toISOString().slice(0, 16)
                  : "",
                tags: editingTask.tags?.join(", ") || "",
                recurrence_type: editingTask.recurrence_rule?.type || "",
                recurrence_interval: editingTask.recurrence_rule?.interval || 1,
              }}
              onSubmit={handleEdit}
              onCancel={() => setEditingTask(null)}
              isSubmitting={isSubmitting}
              submitLabel="Save Changes"
            />
          )}
        </Modal>

        {/* Delete Confirmation */}
        <DeleteConfirm
          isOpen={!!deletingTask}
          taskTitle={deletingTask?.title || ""}
          onConfirm={handleDelete}
          onCancel={() => setDeletingTask(null)}
          isDeleting={isSubmitting}
        />
      </div>
      {user && (
        <div className="lg:sticky lg:top-20">
          <ChatPanel userId={user.id} onTasksChanged={fetchTasks} />
        </div>
      )}
    </main>
  );
}

export default function DashboardPage() {
  return (
    <AuthGuard>
      <DashboardContent />
    </AuthGuard>
  );
}
