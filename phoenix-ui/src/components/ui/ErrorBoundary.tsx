import React from 'react'

interface Props {
  children: React.ReactNode
  fallback?: React.ReactNode
  name?: string
}

interface State {
  hasError: boolean
  error?: Error
}

export class ErrorBoundary extends React.Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error(`[ErrorBoundary${this.props.name ? ` - ${this.props.name}` : ''}]`, error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="rounded-lg border border-red-500/20 bg-red-950/10 p-4 text-sm">
          <p className="text-red-400 font-semibold mb-1">
            ⚠ {this.props.name || 'Component'} failed to render
          </p>
          <p className="text-slate-500 text-xs font-mono">
            {this.state.error?.message}
          </p>
        </div>
      )
    }

    return this.props.children
  }
}
