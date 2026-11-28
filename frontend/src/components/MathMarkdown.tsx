import { Suspense, lazy } from 'react'

const MathMarkdownHeavy = lazy(() =>
  import('./MathMarkdownHeavy').then(m => ({ default: m.MathMarkdownHeavy }))
)

interface MathMarkdownProps {
  content: string
}

export function MathMarkdown({ content }: MathMarkdownProps) {
  return (
    <Suspense fallback={<div className="chat-message">{content}</div>}>
      <MathMarkdownHeavy content={content} />
    </Suspense>
  )
}