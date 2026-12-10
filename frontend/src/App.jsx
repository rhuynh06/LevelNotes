import { useCallback, useEffect, useRef, useState } from 'react';
import './App.css';
import AuthPanel from './components/AuthPanel';
import EditorWorkspace from './components/EditorWorkspace';
import Sidebar from './components/Sidebar';
import { apiRequest } from './api';

function App() {
  const [storedPreferences] = useState(() => {
    try {
      return {
        theme: window.localStorage.getItem('levelnotes-theme') || 'light',
        editor: window.localStorage.getItem('levelnotes-editor') || 'tiptap',
        error: '',
      };
    } catch {
      return {
        theme: 'light',
        editor: 'tiptap',
        error: 'Browser storage is unavailable; preferences will not persist.',
      };
    }
  });
  const [pages, setPages] = useState([]);
  const [selectedPage, setSelectedPage] = useState(null);
  const [blocks, setBlocks] = useState([]);
  const [newPageTitle, setNewPageTitle] = useState('');
  const [darkMode, setDarkMode] = useState(storedPreferences.theme === 'dark');
  const [editorMode, setEditorMode] = useState(storedPreferences.editor);
  const [user, setUser] = useState(null);
  const [levelUp, setLevelUp] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState(storedPreferences.error);
  const [notice, setNotice] = useState('');
  const [saveStatus, setSaveStatus] = useState('');
  const previousLevel = useRef(null);
  const pageRequestSequence = useRef(0);

  const selectPage = useCallback(async (page) => {
    const requestSequence = ++pageRequestSequence.current;
    setSelectedPage(page);
    setBlocks([]);
    if (!page) return;

    try {
      const pageBlocks = await apiRequest(`/pages/${page.id}/blocks`);
      if (requestSequence === pageRequestSequence.current) {
        setBlocks(pageBlocks);
      }
    } catch (error) {
      if (requestSequence === pageRequestSequence.current) {
        setErrorMessage(error.message);
      }
    }
  }, []);

  const loadPages = useCallback(async () => {
    const userPages = await apiRequest('/pages');
    setPages(userPages);
    if (userPages.length > 0) {
      await selectPage(userPages[0]);
    } else {
      setSelectedPage(null);
      setBlocks([]);
    }
  }, [selectPage]);

  const refreshStats = useCallback(async () => {
    const stats = await apiRequest('/user/stats');
    if (previousLevel.current !== null && stats.level > previousLevel.current) {
      setLevelUp(true);
      window.setTimeout(() => setLevelUp(false), 1800);
    }
    previousLevel.current = stats.level;
    setUser(stats);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = darkMode ? 'dark' : 'light';
    try {
      window.localStorage.setItem('levelnotes-theme', darkMode ? 'dark' : 'light');
    } catch {
      setErrorMessage('Your appearance preference could not be saved in this browser.');
    }
  }, [darkMode]);

  useEffect(() => {
    if (!['tiptap', 'contenteditable'].includes(editorMode)) {
      setEditorMode('tiptap');
      return;
    }
    try {
      window.localStorage.setItem('levelnotes-editor', editorMode);
    } catch {
      setErrorMessage('Your editor preference could not be saved in this browser.');
    }
  }, [editorMode]);

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const stats = await apiRequest('/user/stats');
        if (!active) return;
        previousLevel.current = stats.level;
        setUser(stats);
        const userPages = await apiRequest('/pages');
        if (!active) return;
        setPages(userPages);
        if (userPages.length > 0) {
          setSelectedPage(userPages[0]);
          const firstPageBlocks = await apiRequest(`/pages/${userPages[0].id}/blocks`);
          if (active) setBlocks(firstPageBlocks);
        }
      } catch (error) {
        if (active && error.status !== 401) {
          setErrorMessage(error.message);
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    initialize();
    return () => {
      active = false;
    };
  }, []);

  async function handleLogin(username, password) {
    setErrorMessage('');
    setNotice('');
    try {
      await apiRequest('/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      await refreshStats();
      await loadPages();
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  async function handleRegister(username, password) {
    setErrorMessage('');
    setNotice('');
    try {
      await apiRequest('/register', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      setNotice('Account created. Sign in to get started.');
      return true;
    } catch (error) {
      setErrorMessage(error.message);
      return false;
    }
  }

  async function handleLogout() {
    try {
      await apiRequest('/logout', { method: 'POST' });
      setUser(null);
      setPages([]);
      setSelectedPage(null);
      setBlocks([]);
      setNotice('');
      setErrorMessage('');
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  async function handleCreatePage() {
    const title = newPageTitle.trim();
    if (!title) return;
    try {
      const page = await apiRequest('/pages', {
        method: 'POST',
        body: JSON.stringify({ title }),
      });
      setPages((currentPages) => [...currentPages, page]);
      setNewPageTitle('');
      await selectPage(page);
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  async function handleRenamePage(pageId, title) {
    try {
      const updatedPage = await apiRequest(`/pages/${pageId}`, {
        method: 'PUT',
        body: JSON.stringify({ title }),
      });
      setPages((currentPages) => currentPages.map((page) => (
        page.id === pageId ? updatedPage : page
      )));
      setSelectedPage((currentPage) => (
        currentPage?.id === pageId ? updatedPage : currentPage
      ));
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  async function handleMovePage(sourceId, targetId, placement = 'before') {
    const sourcePage = pages.find((page) => page.id === sourceId);
    const remainingPages = pages.filter((page) => page.id !== sourceId);
    const targetIndex = remainingPages.findIndex((page) => page.id === targetId);
    if (!sourcePage || targetIndex < 0) return;

    const nextPages = [...remainingPages];
    nextPages.splice(
      targetIndex + (placement === 'after' ? 1 : 0),
      0,
      sourcePage,
    );
    if (nextPages.every((page, index) => page.id === pages[index]?.id)) return;

    setPages(nextPages);
    try {
      const savedPages = await apiRequest('/pages/reorder', {
        method: 'PUT',
        body: JSON.stringify({ page_ids: nextPages.map((page) => page.id) }),
      });
      setPages(savedPages);
    } catch (error) {
      setPages(pages);
      setErrorMessage(error.message);
    }
  }

  async function handleDeletePage(page) {
    if (!window.confirm(`Delete “${page.title || 'Untitled page'}” and all its blocks?`)) return;
    try {
      await apiRequest(`/pages/${page.id}`, { method: 'DELETE' });
      const remainingPages = pages.filter((currentPage) => currentPage.id !== page.id);
      setPages(remainingPages);
      if (selectedPage?.id === page.id) {
        if (remainingPages.length > 0) {
          await selectPage(remainingPages[0]);
        } else {
          setSelectedPage(null);
          setBlocks([]);
        }
      }
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  async function handleAddBlock(type) {
    if (!selectedPage) return;
    const content = type === 'todo' ? { checked: false, text: '' } : '';
    try {
      const block = await apiRequest('/blocks', {
        method: 'POST',
        body: JSON.stringify({
          page_id: selectedPage.id,
          type,
          content,
          order_index: blocks.length,
        }),
      });
      setBlocks((currentBlocks) => [...currentBlocks, block]);
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  async function handleSaveBlock(blockId, content) {
    setSaveStatus('Saving…');
    try {
      const updatedBlock = await apiRequest(`/blocks/${blockId}`, {
        method: 'PUT',
        body: JSON.stringify({ content }),
      });
      setBlocks((currentBlocks) => currentBlocks.map((block) => (
        block.id === blockId ? updatedBlock : block
      )));
      setSaveStatus('Saved');
      try {
        await refreshStats();
      } catch (error) {
        setErrorMessage(`Saved, but progress could not refresh: ${error.message}`);
      }
    } catch (error) {
      setSaveStatus('Not saved');
      setErrorMessage(error.message);
    }
  }

  async function handleDeleteBlock(blockId) {
    try {
      await apiRequest(`/blocks/${blockId}`, { method: 'DELETE' });
      setBlocks((currentBlocks) => currentBlocks.filter((block) => block.id !== blockId));
      await refreshStats();
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  if (loading) {
    return <main className="loading-screen" role="status">Loading your workspace…</main>;
  }

  if (!user) {
    return (
      <>
        {errorMessage && (
          <div className="global-error" role="alert">
            <span>{errorMessage}</span>
            <button type="button" onClick={() => setErrorMessage('')} aria-label="Dismiss error">×</button>
          </div>
        )}
        <AuthPanel onLogin={handleLogin} onRegister={handleRegister} notice={notice} />
      </>
    );
  }

  return (
    <div className="app-shell">
      <Sidebar
        darkMode={darkMode}
        editorMode={editorMode}
        levelUp={levelUp}
        newPageTitle={newPageTitle}
        onCreatePage={handleCreatePage}
        onDeletePage={handleDeletePage}
        onEditorModeChange={setEditorMode}
        onLogout={handleLogout}
        onMovePage={handleMovePage}
        onNewPageTitleChange={setNewPageTitle}
        onSelectPage={selectPage}
        onThemeChange={() => setDarkMode((isDark) => !isDark)}
        pages={pages}
        selectedPage={selectedPage}
        user={user}
      />
      <div className="workspace-container">
        {errorMessage && (
          <div className="global-error" role="alert">
            <span>{errorMessage}</span>
            <button type="button" onClick={() => setErrorMessage('')} aria-label="Dismiss error">×</button>
          </div>
        )}
        <EditorWorkspace
          blocks={blocks}
          editorMode={editorMode}
          onAddBlock={handleAddBlock}
          onDeleteBlock={handleDeleteBlock}
          onRenamePage={handleRenamePage}
          onSaveBlock={handleSaveBlock}
          page={selectedPage}
          saveStatus={saveStatus}
        />
      </div>
    </div>
  );
}

export default App;
