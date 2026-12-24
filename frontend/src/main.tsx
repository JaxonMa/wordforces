/** 前端入口。本项目代码由 AI 辅助生成，范围见根目录 README.md。 */
import '@fontsource-variable/roboto';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { App } from './App';
import { AuthProvider } from './components/AuthProvider';
import { AppTheme } from './theme';

createRoot(document.getElementById('root')!).render(
  <AppTheme>
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </AppTheme>,
);
