"use client";

import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/Button";
import type { TaskFormData } from "@/types";

interface TaskFormProps {
  initialData?: Partial<TaskFormData>;
  onSubmit: (data: TaskFormData) => Promise<void>;
  onCancel: () => void;
  isSubmitting: boolean;
  submitLabel?: string;
}

const PRIORITY_OPTIONS = [
  { value: "low", label: "Low", color: "text-green-600" },
  { value: "medium", label: "Medium", color: "text-yellow-600" },
  { value: "high", label: "High", color: "text-orange-600" },
  { value: "urgent", label: "Urgent", color: "text-red-600" },
];

const RECURRENCE_OPTIONS = [
  { value: "", label: "None" },
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
];

export function TaskForm({
  initialData,
  onSubmit,
  onCancel,
  isSubmitting,
  submitLabel = "Create Task",
}: TaskFormProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<TaskFormData>({
    defaultValues: {
      title: "",
      description: "",
      priority: "medium",
      due_date: "",
      tags: "",
      recurrence_type: "",
      recurrence_interval: 1,
      ...initialData,
    },
  });

  const handleFormSubmit = async (data: TaskFormData) => {
    await onSubmit(data);
  };

  const inputClass =
    "w-full px-3 py-2 border rounded-lg transition-colors bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 dark:placeholder:text-zinc-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-zinc-100 disabled:cursor-not-allowed dark:disabled:bg-zinc-800 border-zinc-300 dark:border-zinc-700 text-sm";

  const labelClass =
    "block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-1";

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
      {/* Title */}
      <div>
        <label htmlFor="title" className={labelClass}>
          Title <span className="text-red-500">*</span>
        </label>
        <input
          id="title"
          type="text"
          placeholder="What needs to be done?"
          disabled={isSubmitting}
          className={inputClass}
          {...register("title", {
            required: "Title is required",
            minLength: { value: 1, message: "Title cannot be empty" },
            maxLength: { value: 255, message: "Title must be less than 255 characters" },
            validate: (value) => value.trim().length > 0 || "Title cannot be only whitespace",
          })}
        />
        {errors.title && (
          <p className="mt-1 text-xs text-red-500">{errors.title.message}</p>
        )}
      </div>

      {/* Description */}
      <div>
        <label htmlFor="description" className={labelClass}>
          Description
        </label>
        <textarea
          id="description"
          rows={2}
          placeholder="Add details..."
          disabled={isSubmitting}
          className={`${inputClass} resize-none`}
          {...register("description", {
            maxLength: { value: 2000, message: "Description must be less than 2000 characters" },
          })}
        />
        {errors.description && (
          <p className="mt-1 text-xs text-red-500">{errors.description.message}</p>
        )}
      </div>

      {/* Priority & Due Date row */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label htmlFor="priority" className={labelClass}>
            Priority
          </label>
          <select
            id="priority"
            disabled={isSubmitting}
            className={inputClass}
            {...register("priority")}
          >
            {PRIORITY_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="due_date" className={labelClass}>
            Due Date
          </label>
          <input
            id="due_date"
            type="datetime-local"
            disabled={isSubmitting}
            className={inputClass}
            {...register("due_date")}
          />
        </div>
      </div>

      {/* Tags */}
      <div>
        <label htmlFor="tags" className={labelClass}>
          Tags <span className="text-zinc-400 text-xs">(comma separated)</span>
        </label>
        <input
          id="tags"
          type="text"
          placeholder="work, urgent, meeting"
          disabled={isSubmitting}
          className={inputClass}
          {...register("tags")}
        />
      </div>

      {/* Recurrence */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label htmlFor="recurrence_type" className={labelClass}>
            Repeat
          </label>
          <select
            id="recurrence_type"
            disabled={isSubmitting}
            className={inputClass}
            {...register("recurrence_type")}
          >
            {RECURRENCE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="recurrence_interval" className={labelClass}>
            Every N
          </label>
          <input
            id="recurrence_interval"
            type="number"
            min={1}
            max={365}
            disabled={isSubmitting}
            className={inputClass}
            {...register("recurrence_interval", { valueAsNumber: true })}
          />
        </div>
      </div>

      {/* Actions */}
      <div className="flex justify-end gap-3 pt-3 border-t border-zinc-100 dark:border-zinc-800">
        <Button
          type="button"
          variant="secondary"
          size="sm"
          onClick={onCancel}
          disabled={isSubmitting}
        >
          Cancel
        </Button>
        <Button type="submit" size="sm" isLoading={isSubmitting}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
