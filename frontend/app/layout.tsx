// frontend/app/layout.tsx

import type { Metadata } from 'next';
import { ReactNode } from 'react';
import Navbar from '@/components/Navbar';
import { AuthProvider } from '@/hooks/useAuth';
import { NotificationProvider } from '@/context/NotificationContext';
import './globals.css';

export const metadata: Metadata = {
  title: {
    default: 'TaskFlow - Smart Task Management',
    template: '%s | TaskFlow'
  },
  description: 'A modern task management app with priorities, tags, reminders, and recurring tasks.',
};

export default function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <html lang="en">
      <body className="font-sans antialiased">
        <NotificationProvider>
          <AuthProvider>
            <div className="min-h-screen flex flex-col">
              <Navbar />

              <main className="flex-1 py-6">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                  {children}
                </div>
              </main>

              <footer className="border-t border-zinc-200/50 dark:border-zinc-800/50 mt-auto">
                <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8">
                  <p className="text-center text-xs text-zinc-400 dark:text-zinc-600">
                    TaskFlow &copy; {new Date().getFullYear()}
                  </p>
                </div>
              </footer>
            </div>
          </AuthProvider>
        </NotificationProvider>
      </body>
    </html>
  );
}
