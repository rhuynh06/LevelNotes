import { useEffect, useRef, useState } from 'react';
import { generateHTML, generateJSON } from '@tiptap/core';
import { EditorContent, useEditor } from '@tiptap/react';
import Placeholder from '@tiptap/extension-placeholder';
import StarterKit from '@tiptap/starter-kit';

const editorExtensions = [
  StarterKit,
  Placeholder.configure({ placeholder: 'Start writing…' }),
];

function toDocument(content) {
  if (content && typeof content === 'object' && content.type === 'doc') {
    return content;
  }

  const text = typeof content === 'string' ? content : '';
  const lines = text.split(/\r\n?|\n/);
  return {
    type: 'doc',
    content: lines.map((line) => ({
      type: 'paragraph',
      ...(line ? { content: [{ type: 'text', text: line }] } : {}),
    })),
  };
}

function toSafeEditorHTML(content) {
  const document = toDocument(content);
  const hasText = document.content.some((node) => node.content?.length);
  return hasText ? generateHTML(document, [StarterKit]) : '';
}

function RichTextEditor({ block, onSave }) {
  const editor = useEditor({
    extensions: editorExtensions,
    content: toDocument(block.content),
    editorProps: {
      attributes: {
        class: 'block-editable rich-text-content',
        'aria-label': 'Text block',
      },
    },
    onBlur: ({ editor: currentEditor }) => onSave(currentEditor.getJSON()),
  });

  if (!editor) return <div className="editor-loading">Loading editor…</div>;

  return (
    <div className="rich-editor">
      <div className="editor-toolbar" role="toolbar" aria-label="Text formatting">
        <button
          type="button"
          aria-label="Bold"
          aria-pressed={editor.isActive('bold')}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => editor.chain().focus().toggleBold().run()}
        >
          <strong>B</strong>
        </button>
        <button
          type="button"
          aria-label="Italic"
          aria-pressed={editor.isActive('italic')}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => editor.chain().focus().toggleItalic().run()}
        >
          <em>I</em>
        </button>
        <button
          type="button"
          aria-label="Bullet list"
          aria-pressed={editor.isActive('bulletList')}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => editor.chain().focus().toggleBulletList().run()}
        >
          • List
        </button>
        <button
          type="button"
          aria-label="Numbered list"
          aria-pressed={editor.isActive('orderedList')}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => editor.chain().focus().toggleOrderedList().run()}
        >
          1. List
        </button>
      </div>
      <EditorContent editor={editor} />
    </div>
  );
}

function ClassicTextEditor({ block, onSave }) {
  const initialHTML = useRef(toSafeEditorHTML(block.content));

  return (
    <div
      className="block-editable classic-editor"
      contentEditable
      suppressContentEditableWarning
      dangerouslySetInnerHTML={{ __html: initialHTML.current }}
      data-placeholder="Start writing…"
      aria-label="Classic text block"
      onBlur={(event) => {
        onSave(generateJSON(event.currentTarget.innerHTML, [StarterKit]));
      }}
    />
  );
}

function TodoEditor({ block, onSave }) {
  const [checked, setChecked] = useState(Boolean(block.content?.checked));
  const [text, setText] = useState(
    typeof block.content?.text === 'string' ? block.content.text : '',
  );

  useEffect(() => {
    setChecked(Boolean(block.content?.checked));
    setText(typeof block.content?.text === 'string' ? block.content.text : '');
  }, [block.content]);

  return (
    <>
      <input
        className="todo-checkbox"
        type="checkbox"
        checked={checked}
        aria-label="Mark task complete"
        onChange={(event) => {
          setChecked(event.target.checked);
          onSave({ checked: event.target.checked, text });
        }}
      />
      <input
        className={`todo-text ${checked ? 'completed' : ''}`}
        type="text"
        value={text}
        placeholder="Write a task"
        aria-label="Task text"
        onChange={(event) => {
          setText(event.target.value);
        }}
        onBlur={() => {
          onSave({ checked, text });
        }}
      />
    </>
  );
}

export default function BlockEditor({ block, editorMode, onDelete, onSave }) {
  return (
    <div className={`block-row ${block.type === 'todo' ? 'todo-block' : ''}`}>
      {block.type === 'todo' ? (
        <TodoEditor block={block} onSave={(content) => onSave(block.id, content)} />
      ) : editorMode === 'tiptap' ? (
        <RichTextEditor
          block={block}
          onSave={(content) => onSave(block.id, content)}
        />
      ) : (
        <ClassicTextEditor
          block={block}
          onSave={(content) => onSave(block.id, content)}
        />
      )}
      <button
        className="icon-button delete-block"
        type="button"
        onClick={() => onDelete(block.id)}
        aria-label="Delete block"
        title="Delete block"
      >
        ×
      </button>
    </div>
  );
}
