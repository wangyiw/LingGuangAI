import { Loader2, Send, Sparkles } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

interface GenerateEvent {
    stage: string
    type: string
    content: any
}

function App() {
    const [input, setInput] = useState('')
    const [isGenerating, setIsGenerating] = useState(false)
    const [architectPlan, setArchitectPlan] = useState<any>(null)
    const [generatedCode, setGeneratedCode] = useState('')
    const [logs, setLogs] = useState<string[]>([])
    const iframeRef = useRef<HTMLIFrameElement>(null)

    const addLog = (message: string) => {
        setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ${message}`])
    }

    const handleGenerate = async () => {
        if (!input.trim() || isGenerating) return

        setIsGenerating(true)
        setArchitectPlan(null)
        setGeneratedCode('')
        setLogs([])
        addLog('开始生成应用...')

        try {
            const response = await fetch('/generate/stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    user_input: input,
                    chat_id: `chat_${Date.now()}`,
                    options: {},
                }),
            })

            if (!response.body) {
                throw new Error('无法获取响应流')
            }

            const reader = response.body.getReader()
            const decoder = new TextDecoder()
            let buffer = ''

            while (true) {
                const { done, value } = await reader.read()
                if (done) break

                buffer += decoder.decode(value, { stream: true })
                const lines = buffer.split('\n\n')
                buffer = lines.pop() || ''

                for (const line of lines) {
                    if (!line.trim()) continue

                    const eventMatch = line.match(/^event: (.+)$/m)
                    const dataMatch = line.match(/^data: (.+)$/m)

                    if (dataMatch) {
                        try {
                            const eventData = JSON.parse(dataMatch[1])
                            const payload: GenerateEvent = eventData.data

                            if (payload.stage === 'architect') {
                                if (payload.type === 'chunk') {
                                    addLog(`架构规划中: ${payload.content}`)
                                } else if (payload.type === 'plan') {
                                    setArchitectPlan(payload.content)
                                    addLog(`架构规划完成: ${payload.content.type}`)
                                }
                            } else if (payload.stage === 'expert') {
                                if (payload.type === 'chunk') {
                                    setGeneratedCode(prev => prev + payload.content)
                                }
                            } else if (payload.stage === 'done') {
                                addLog('生成完成!')
                                break
                            }
                        } catch (e) {
                            console.error('解析 SSE 数据失败:', e)
                        }
                    }
                }
            }
        } catch (error) {
            console.error('生成失败:', error)
            addLog(`错误: ${error}`)
        } finally {
            setIsGenerating(false)
        }
    }

    useEffect(() => {
        if (generatedCode && iframeRef.current) {
            const iframe = iframeRef.current
            const doc = iframe.contentDocument || iframe.contentWindow?.document
            if (doc) {
                doc.open()
                doc.write(generatedCode)
                doc.close()
            }
        }
    }, [generatedCode])

    return (
        <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white">
            <div className="container mx-auto px-4 py-8 max-w-7xl">
                <header className="text-center mb-12">
                    <div className="flex items-center justify-center gap-3 mb-4">
                        <Sparkles className="w-10 h-10 text-blue-400" />
                        <h1 className="text-5xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
                            让复杂，变简单
                        </h1>
                    </div>
                    <p className="text-gray-400 text-lg">一句话生成你想要的应用</p>
                </header>

                <div className="mb-8">
                    <div className="relative max-w-3xl mx-auto">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyPress={(e) => e.key === 'Enter' && handleGenerate()}
                            placeholder="描述你想要的应用，例如：帮我做一个个人简历网页"
                            className="w-full px-6 py-4 bg-gray-800/50 border border-gray-700 rounded-2xl text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent backdrop-blur-sm"
                            disabled={isGenerating}
                        />
                        <button
                            onClick={handleGenerate}
                            disabled={isGenerating || !input.trim()}
                            className="absolute right-2 top-1/2 -translate-y-1/2 p-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:cursor-not-allowed rounded-xl transition-colors"
                        >
                            {isGenerating ? (
                                <Loader2 className="w-5 h-5 animate-spin" />
                            ) : (
                                <Send className="w-5 h-5" />
                            )}
                        </button>
                    </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div className="lg:col-span-2 bg-gray-800/30 backdrop-blur-sm rounded-2xl border border-gray-700 overflow-hidden">
                        <div className="bg-gray-800/50 px-6 py-3 border-b border-gray-700">
                            <h2 className="text-lg font-semibold">应用预览</h2>
                        </div>
                        <div className="relative" style={{ height: '600px' }}>
                            {generatedCode ? (
                                <iframe
                                    ref={iframeRef}
                                    sandbox="allow-scripts allow-same-origin"
                                    className="w-full h-full bg-white"
                                    title="Generated App"
                                />
                            ) : (
                                <div className="flex items-center justify-center h-full text-gray-500">
                                    <div className="text-center">
                                        <Sparkles className="w-16 h-16 mx-auto mb-4 opacity-50" />
                                        <p>在上方输入框描述你想要的应用</p>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>

                    <div className="bg-gray-800/30 backdrop-blur-sm rounded-2xl border border-gray-700 overflow-hidden">
                        <div className="bg-gray-800/50 px-6 py-3 border-b border-gray-700">
                            <h2 className="text-lg font-semibold">生成日志</h2>
                        </div>
                        <div className="p-4 h-[600px] overflow-y-auto">
                            {architectPlan && (
                                <div className="mb-4 p-3 bg-blue-900/20 border border-blue-700/30 rounded-lg">
                                    <h3 className="text-sm font-semibold text-blue-400 mb-2">架构规划</h3>
                                    <div className="text-xs text-gray-300 space-y-1">
                                        <p><span className="text-gray-500">类型:</span> {architectPlan.type}</p>
                                        <p><span className="text-gray-500">框架:</span> {architectPlan.tech_stack?.framework}</p>
                                        {architectPlan.features && (
                                            <div>
                                                <span className="text-gray-500">功能:</span>
                                                <ul className="list-disc list-inside ml-2">
                                                    {architectPlan.features.map((f: string, i: number) => (
                                                        <li key={i}>{f}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            )}
                            <div className="space-y-1">
                                {logs.map((log, i) => (
                                    <div key={i} className="text-xs text-gray-400 font-mono break-all">
                                        {log}
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default App
