import { useEffect, useState } from 'react';
import BlockEditor from './BlockEditor';

export default function EditorWorkspace({
  blocks,
  editorMode,
  onAddBlock,
  onDeleteBlock,
  onRenamePage,
  onSaveBlock,
  page,
  saveStatus,
}) {
  const [title, setTitle] = useState(page?.title || '');

  useEffect(() => {
    setTitle(page?.title || '');
  }, [page?.id, page?.title]);

  if (!page) {
    return (
      <main className="workspace welcome-workspace">
        <div className="welcome-card">
          <img
            className="welcome-logo"
            src={`${import.meta.env.BASE_URL}logo.png`}
            alt="LevelNotes logo"
          />
          <p className="eyebrow">A LITTLE PROGRESS, EVERY DAY</p>
          <h1>Make room for your thoughts.</h1>
          <p>
            Choose a page from your library or create a new one to start writing.
            Every word moves you forward.
          </p>
        </div>
      </main>
    );
  }

  function saveTitle() {
    const nextTitle = title.trim();
    if (nextTitle && nextTitle !== page.title) {
      onRenamePage(page.id, nextTitle);
    } else if (!nextTitle) {
      setTitle(page.title);
    }
  }

  return (
    <main className="workspace">
      <header className="workspace-header">
        <div className="breadcrumb">My pages <span aria-hidden="true">/</span> {page.title}</div>
        <div className="save-status" role="status" aria-live="polite">
          {saveStatus}
        </div>
      </header>
      <section className="document">
        <input
          className="page-title"
          aria-label="Page title"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          onBlur={saveTitle}
          onKeyDown={(event) => {
            if (event.key === 'Enter') {
              event.preventDefault();
              event.currentTarget.blur();
            }
          }}
          maxLength={100}
        />
        <div className="document-meta">
          <span>{blocks.length} {blocks.length === 1 ? 'block' : 'blocks'}</span>
          <span>Changes save when you finish editing a block</span>
        </div>
        <div className="block-list">
          {blocks.map((block) => (
            <BlockEditor
              key={block.id}
              block={block}
              editorMode={editorMode}
              onDelete={onDeleteBlock}
              onSave={onSaveBlock}
            />
          ))}
        </div>
        <div className="add-block-actions">
          <button className="secondary-button" type="button" onClick={() => onAddBlock('text')}>
            <span aria-hidden="true">＋</span> Text block
          </button>
          <button className="secondary-button" type="button" onClick={() => onAddBlock('todo')}>
            <span aria-hidden="true">☐</span> Task
          </button>
        </div>
      </section>
    </main>
  );
}
