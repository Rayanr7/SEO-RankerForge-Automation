import { Fragment } from 'react';

function flushList(blocks, list, ordered, key) {
  if (!list.length) return;
  const Tag = ordered ? 'ol' : 'ul';
  blocks.push(
    <Tag key={`list-${key}`}>
      {list.map((item, index) => <li key={`${key}-${index}`}>{item}</li>)}
    </Tag>,
  );
}

export default function ArticleContent({ content }) {
  const blocks = [];
  let list = [];
  let ordered = false;

  content.split('\n').forEach((rawLine, index) => {
    const line = rawLine.trim();
    const bullet = line.match(/^[-*]\s+(.+)$/);
    const numbered = line.match(/^\d+[.)]\s+(.+)$/);
    if (bullet || numbered) {
      const nextOrdered = Boolean(numbered);
      if (list.length && ordered !== nextOrdered) {
        flushList(blocks, list, ordered, index);
        list = [];
      }
      ordered = nextOrdered;
      list.push((bullet || numbered)[1]);
      return;
    }

    flushList(blocks, list, ordered, index);
    list = [];
    if (!line) return;
    if (line.startsWith('### ')) {
      blocks.push(<h3 key={index}>{line.slice(4)}</h3>);
    } else if (line.startsWith('## ')) {
      blocks.push(<h2 key={index}>{line.slice(3)}</h2>);
    } else if (line.startsWith('# ')) {
      blocks.push(<h2 key={index}>{line.slice(2)}</h2>);
    } else {
      blocks.push(<p key={index}>{line}</p>);
    }
  });

  flushList(blocks, list, ordered, 'end');
  return <Fragment>{blocks}</Fragment>;
}
