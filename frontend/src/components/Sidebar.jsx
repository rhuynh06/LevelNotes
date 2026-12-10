import { useRef, useState } from 'react';

export default function Sidebar({
  darkMode,
  editorMode,
  levelUp,
  newPageTitle,
  onCreatePage,
  onDeletePage,
  onEditorModeChange,
  onLogout,
  onMovePage,
  onNewPageTitleChange,
  onSelectPage,
  onThemeChange,
  pages,
  selectedPage,
  user,
}) {
  const [draggedPageId, setDraggedPageId] = useState(null);
  const [dropTarget, setDropTarget] = useState(null);
  const dragState = useRef(null);

  function handleCreatePage(event) {
    event.preventDefault();
    onCreatePage();
  }

  function startPageDrag(event, pageId) {
    if (!event.isPrimary || (event.pointerType === 'mouse' && event.button !== 0)) return;
    event.preventDefault();
    dragState.current = { sourceId: pageId, targetId: null, placement: 'before' };
    setDraggedPageId(pageId);
    setDropTarget(null);
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function trackPageDrag(event) {
    if (!dragState.current) return;
    const target = document
      .elementFromPoint(event.clientX, event.clientY)
      ?.closest('[data-page-id]');
    const targetId = target ? Number(target.dataset.pageId) : null;
    if (!targetId || targetId === dragState.current.sourceId) {
      dragState.current.targetId = null;
      setDropTarget(null);
      return;
    }

    const targetBounds = target.getBoundingClientRect();
    const placement = event.clientY >= targetBounds.top + targetBounds.height / 2
      ? 'after'
      : 'before';
    dragState.current.targetId = targetId;
    dragState.current.placement = placement;
    setDropTarget({ pageId: targetId, placement });
  }

  function finishPageDrag(event, cancelled = false) {
    if (!dragState.current) return;
    const { sourceId, targetId, placement } = dragState.current;
    dragState.current = null;
    setDraggedPageId(null);
    setDropTarget(null);
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    if (!cancelled && targetId) {
      onMovePage(sourceId, targetId, placement);
    }
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <button className="brand-link" type="button" onClick={() => onSelectPage(null)}>
          <img
            className="brand-logo"
            src={`${import.meta.env.BASE_URL}logo.png`}
            alt=""
            aria-hidden="true"
          />
          <span>
            <strong>LevelNotes</strong>
            <small>Your space to think</small>
          </span>
        </button>
      </div>

      <form className="new-page-form" onSubmit={handleCreatePage}>
        <label className="sr-only" htmlFor="new-page-title">New page title</label>
        <input
          id="new-page-title"
          value={newPageTitle}
          onChange={(event) => onNewPageTitleChange(event.target.value)}
          placeholder="Name a new page"
          maxLength={100}
          required
        />
        <button className="primary-button" type="submit">New page</button>
      </form>

      <div className="section-label">
        <span>YOUR PAGES</span>
        <span className="section-hint">DRAG TO REORDER</span>
      </div>
      <nav className="page-list" aria-label="Your pages" role="list">
        {pages.length === 0 ? (
          <p className="sidebar-empty">Your pages will appear here.</p>
        ) : pages.map((page, index) => (
          <div
            className={[
              'page-item',
              selectedPage?.id === page.id && 'selected',
              draggedPageId === page.id && 'dragging',
              dropTarget?.pageId === page.id && `drop-${dropTarget.placement}`,
            ].filter(Boolean).join(' ')}
            key={page.id}
            data-page-id={page.id}
            role="listitem"
            aria-roledescription="sortable page"
          >
            <button
              className="page-drag-handle"
              type="button"
              aria-label={`Drag ${page.title || 'untitled page'} to reorder`}
              title="Drag to reorder"
              onPointerDown={(event) => startPageDrag(event, page.id)}
              onPointerMove={trackPageDrag}
              onPointerUp={finishPageDrag}
              onPointerCancel={(event) => finishPageDrag(event, true)}
            >
              ⠿
            </button>
            <button
              className="page-select"
              type="button"
              onClick={() => onSelectPage(page)}
              aria-current={selectedPage?.id === page.id ? 'page' : undefined}
            >
              <span className="page-icon" aria-hidden="true">▤</span>
              <span className="page-name">{page.title || 'Untitled page'}</span>
            </button>
            <div className="page-reorder-controls">
              <button
                className="icon-button"
                type="button"
                disabled={index === 0}
                onClick={() => onMovePage(page.id, pages[index - 1].id)}
                aria-label={`Move ${page.title || 'untitled page'} up`}
                title="Move up"
              >
                ↑
              </button>
              <button
                className="icon-button"
                type="button"
                disabled={index === pages.length - 1}
                onClick={() => onMovePage(page.id, pages[index + 1].id, 'after')}
                aria-label={`Move ${page.title || 'untitled page'} down`}
                title="Move down"
              >
                ↓
              </button>
            </div>
            <button
              className="icon-button delete-page"
              type="button"
              onClick={() => onDeletePage(page)}
              aria-label={`Delete ${page.title || 'untitled page'}`}
              title="Delete page"
            >
              ×
            </button>
          </div>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <section className="progress-card" aria-label="Writing progress">
          <div className="progress-heading">
            <span>Writing progress</span>
            <span className="level-badge">LV {user.level}</span>
          </div>
          <div className="progress-track">
            <div
              className="progress-fill"
              style={{
                width: `${Math.min(
                  100,
                  (user.progress / Math.max(user.next_level_words, 1)) * 100,
                )}%`,
              }}
            />
          </div>
          <div className="progress-caption">
            {user.progress} / {user.next_level_words} words
          </div>
          {levelUp && <p className="level-up-message" role="status">Level up!</p>}
        </section>

        <label className="setting-row">
          <span>Editor</span>
          <select
            value={editorMode}
            onChange={(event) => onEditorModeChange(event.target.value)}
            aria-label="Text editor"
          >
            <option value="tiptap">Rich text</option>
            <option value="contenteditable">Classic</option>
          </select>
        </label>
        <button
          className="setting-button"
          type="button"
          onClick={onThemeChange}
          aria-pressed={darkMode}
        >
          <span aria-hidden="true">{darkMode ? '☼' : '◐'}</span>
          {darkMode ? 'Light appearance' : 'Dark appearance'}
        </button>

        <div className="account-row">
          <span className="avatar" aria-hidden="true">
            {(user.username || '?').slice(0, 1).toUpperCase()}
          </span>
          <span className="account-name">{user.username}</span>
          <button className="icon-button" type="button" onClick={onLogout} aria-label="Sign out">
            ↗
          </button>
        </div>
      </div>
    </aside>
  );
}
