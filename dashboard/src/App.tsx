import { DashboardPage } from './pages/DashboardPage';
import { ChatGatePage } from './pages/ChatGatePage';

export function App() {
  const path = window.location.pathname.replace(/\/+$/, '') || '/';
  return path === '/chat' ? <ChatGatePage /> : <DashboardPage />;
}
