import React, { useState, useEffect, useRef } from "react";
import { sendChatMessage } from "../api/client";
import type { ChatMessage, Telemetry, RelayChannel } from "../types";

interface AIChatbotProps {
  telemetry: Telemetry | null;
  relayStates: Record<number, boolean>;
}

export default function AIChatbot({ telemetry, relayStates }: AIChatbotProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [simulationWarning, setSimulationWarning] = useState<string | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const quickPrompts = [
    {
      ar: "هل توجد مؤشرات على انقطاع الطاقة خلال الـ 15 دقيقة القادمة؟",
      en: "Are there indicators of an outage in the next 15 minutes?"
    },
    {
      ar: "تحليل استقرار الأحمال وتشغيل المكيفات",
      en: "Analyze load stability and running AC units"
    },
    {
      ar: "ما هي القراءات الحالية المكتشفة من الحساسات؟",
      en: "What are the current sensor readings?"
    }
  ];

  // Auto-scroll to bottom of chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function handleSend(text: string) {
    if (!text.trim() || loading) return;

    const userMsg: ChatMessage = { role: "user", content: text };
    const updatedHistory = [...messages, userMsg];
    setMessages(updatedHistory);
    setInput("");
    setLoading(true);
    setSimulationWarning(null);

    try {
      // Exclude messages system role if any, send list to API
      const res = await sendChatMessage(text, messages);
      setMessages((prev) => [...prev, { role: "assistant", content: res.response }]);
      if (res.warning) {
        setSimulationWarning(res.warning);
      }
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "❌ **Failed to contact AI Assistant.** Make sure the backend service is running and connected."
        }
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleClear() {
    setMessages([]);
    setSimulationWarning(null);
  }

  // Safe markdown-to-element converter
  function renderMarkdown(text: string) {
    const lines = text.split("\n");
    return lines.map((line, idx) => {
      let trimmed = line.trim();

      // Headings
      if (trimmed.startsWith("###")) {
        return (
          <h4 key={idx} className="text-base font-bold text-cyan-400 mt-3 mb-1">
            {trimmed.replace(/^###\s*/, "")}
          </h4>
        );
      }
      if (trimmed.startsWith("####")) {
        return (
          <h5 key={idx} className="text-sm font-semibold text-emerald-400 mt-2 mb-1">
            {trimmed.replace(/^####\s*/, "")}
          </h5>
        );
      }

      // Unordered lists
      if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
        const content = trimmed.substring(2);
        return (
          <div key={idx} className="flex items-start ml-4 my-1 text-sm text-gray-300">
            <span className="text-cyan-500 mr-2">•</span>
            <span>{parseInlineFormatting(content)}</span>
          </div>
        );
      }

      // Empty lines
      if (!trimmed) {
        return <div key={idx} className="h-2" />;
      }

      // Regular paragraphs
      return (
        <p key={idx} className="text-sm text-gray-300 my-1 leading-relaxed">
          {parseInlineFormatting(line)}
        </p>
      );
    });
  }

  // Parse bold (**text**) and code (`text`) inline formatting
  function parseInlineFormatting(text: string): React.ReactNode[] {
    const parts: React.ReactNode[] = [];
    let currentText = text;
    let keyIndex = 0;

    while (currentText.length > 0) {
      const boldMatch = currentText.match(/\*\*(.*?)\*\*/);
      const codeMatch = currentText.match(/`(.*?)`/);

      // Determine which match is first
      const boldIdx = boldMatch && boldMatch.index !== undefined ? boldMatch.index : -1;
      const codeIdx = codeMatch && codeMatch.index !== undefined ? codeMatch.index : -1;

      if (boldIdx !== -1 && (codeIdx === -1 || boldIdx < codeIdx)) {
        // Handle bold
        if (boldIdx > 0) {
          parts.push(currentText.substring(0, boldIdx));
        }
        parts.push(
          <strong key={`b-${keyIndex++}`} className="font-bold text-white">
            {boldMatch![1]}
          </strong>
        );
        currentText = currentText.substring(boldIdx + boldMatch![0].length);
      } else if (codeIdx !== -1 && (boldIdx === -1 || codeIdx < boldIdx)) {
        // Handle inline code
        if (codeIdx > 0) {
          parts.push(currentText.substring(0, codeIdx));
        }
        parts.push(
          <code key={`c-${keyIndex++}`} className="px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800 text-xs font-mono text-cyan-300">
            {codeMatch![1]}
          </code>
        );
        currentText = currentText.substring(codeIdx + codeMatch![0].length);
      } else {
        // No matches left
        parts.push(currentText);
        break;
      }
    }

    return parts;
  }

  // Live sensor values helper
  const liveVoltage = telemetry?.voltage ?? 0;
  const liveCurrent = telemetry?.current ?? 0;
  const liveTemp = telemetry?.temperature ?? 0;

  return (
    <div className="bg-slate-900/40 backdrop-blur-md border border-slate-800 rounded-xl overflow-hidden shadow-2xl flex flex-col h-[650px]">
      
      {/* Simulation Warning Banner */}
      {simulationWarning && (
        <div className="bg-amber-950/70 border-b border-amber-800 px-4 py-2 text-xs text-amber-300 flex items-center gap-2">
          <svg className="w-4 h-4 animate-pulse flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>{simulationWarning}</span>
        </div>
      )}

      {/* Main Terminal Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 flex-grow overflow-hidden">
        
        {/* Left Panel: SCADA Live Grid Context */}
        <div className="md:col-span-1 border-r border-slate-800/80 p-4 bg-slate-950/30 flex flex-col justify-between overflow-y-auto">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse"></span>
              Live Grid Context
            </h3>
            
            <div className="space-y-4">
              {/* Voltage Card */}
              <div className="bg-slate-900/60 border border-slate-800/50 rounded-lg p-3">
                <span className="text-[10px] uppercase font-semibold text-slate-500 block">Line Voltage</span>
                <div className="flex items-baseline gap-1.5 mt-1">
                  <span className={`text-2xl font-bold tracking-tight ${
                    liveVoltage < 180 || liveVoltage > 270 ? "text-red-400" : liveVoltage < 200 || liveVoltage > 250 ? "text-amber-400" : "text-cyan-400"
                  }`}>{liveVoltage.toFixed(1)}</span>
                  <span className="text-xs text-slate-500 font-medium">V</span>
                </div>
                <div className="mt-1 text-[10px] text-slate-500 flex justify-between">
                  <span>Nominal: 230V</span>
                  <span>{liveVoltage < 200 ? "⚠️ Drop Detected" : "Status: Nominal"}</span>
                </div>
              </div>

              {/* Current Card */}
              <div className="bg-slate-900/60 border border-slate-800/50 rounded-lg p-3">
                <span className="text-[10px] uppercase font-semibold text-slate-500 block">Load Current</span>
                <div className="flex items-baseline gap-1.5 mt-1">
                  <span className={`text-2xl font-bold tracking-tight ${
                    liveCurrent >= 28 ? "text-red-400" : liveCurrent >= 25 ? "text-amber-400" : "text-emerald-400"
                  }`}>{liveCurrent.toFixed(1)}</span>
                  <span className="text-xs text-slate-500 font-medium">A</span>
                </div>
                <div className="mt-1 text-[10px] text-slate-500 flex justify-between">
                  <span>Max Limit: 28A</span>
                  <span>{liveCurrent > 25 ? "⚠️ Heavy Load" : "Status: Normal"}</span>
                </div>
              </div>

              {/* Temperature Card */}
              <div className="bg-slate-900/60 border border-slate-800/50 rounded-lg p-3">
                <span className="text-[10px] uppercase font-semibold text-slate-500 block">Ambient Temp</span>
                <div className="flex items-baseline gap-1.5 mt-1">
                  <span className={`text-2xl font-bold tracking-tight ${
                    liveTemp >= 55 ? "text-red-400" : liveTemp >= 45 ? "text-amber-400" : "text-slate-200"
                  }`}>{liveTemp.toFixed(1)}</span>
                  <span className="text-xs text-slate-500 font-medium">°C</span>
                </div>
                <div className="mt-1 text-[10px] text-slate-500 flex justify-between">
                  <span>Danger: 55°C</span>
                  <span>{liveTemp > 45 ? "⚠️ Overheating" : "Status: Safe"}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Relays Section */}
          <div className="mt-6 border-t border-slate-800/80 pt-4">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-3">Relay Outputs</span>
            <div className="grid grid-cols-2 gap-2 text-[11px]">
              {[1, 2, 3, 4].map((ch) => {
                const label = ch === 1 ? "CH1 (Backup)" : ch === 2 ? "CH2 (Load)" : ch === 3 ? "CH3 (Aux)" : "CH4 (Spare)";
                const active = relayStates[ch] || false;
                return (
                  <div key={ch} className="bg-slate-900/40 border border-slate-800/60 rounded p-1.5 flex items-center justify-between">
                    <span className="text-slate-400 font-medium truncate">{label}</span>
                    <span className={`w-2.5 h-2.5 rounded-full ${active ? "bg-emerald-500 shadow-[0_0_8px_#10b981]" : "bg-slate-800"}`}></span>
                  </div>
                );
              })}
            </div>
          </div>

        </div>

        {/* Right Panel: Spacious Console Area */}
        <div className="md:col-span-3 flex flex-col overflow-hidden bg-slate-950/20">
          
          {/* Header Controls */}
          <div className="flex justify-between items-center px-4 py-3 border-b border-slate-800 bg-slate-900/10">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></div>
              <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">AI Grid Diagnostic Link</span>
            </div>
            <button
              onClick={handleClear}
              className="text-[11px] text-slate-400 hover:text-red-400 transition-colors flex items-center gap-1 bg-slate-900 border border-slate-800 rounded px-2.5 py-1"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
              Clear Log
            </button>
          </div>

          {/* Messages Feed */}
          <div className="flex-grow overflow-y-auto p-4 space-y-4">
            
            {/* Operator welcome message */}
            <div className="flex items-start gap-3 bg-slate-900/30 border border-slate-800/30 rounded-lg p-4 max-w-3xl">
              <div className="w-8 h-8 rounded-lg bg-cyan-950 border border-cyan-800 flex items-center justify-center text-cyan-400 font-bold text-sm flex-shrink-0">
                AI
              </div>
              <div>
                <h4 className="text-xs font-bold text-slate-400">PowerGuard Control Room Assistant</h4>
                <p className="text-sm text-gray-300 mt-1.5 leading-relaxed">
                  Welcome, Power Station Operator. I am connected to the live telemetry and historical time-series logs of this station. 
                  I can analyze thermal loads, evaluate line voltages, and run **15-minute predictive analysis** to forecast grid failures or outages.
                </p>
                <p className="text-xs text-slate-500 mt-2 font-mono">
                  Ready for operator instructions. Ask anything in English or Arabic.
                </p>
              </div>
            </div>

            {/* Render conversation messages */}
            {messages.map((msg, idx) => {
              const isUser = msg.role === "user";
              return (
                <div
                  key={idx}
                  className={`flex items-start gap-3 max-w-3xl ${isUser ? "ml-auto flex-row-reverse" : ""}`}
                >
                  <div className={`w-8 h-8 rounded-lg flex items-center justify-center font-bold text-sm flex-shrink-0 ${
                    isUser 
                      ? "bg-slate-800 border border-slate-700 text-slate-200" 
                      : "bg-cyan-950 border border-cyan-800 text-cyan-400"
                  }`}>
                    {isUser ? "OP" : "AI"}
                  </div>
                  <div className={`rounded-lg p-3.5 border ${
                    isUser 
                      ? "bg-slate-900/80 border-slate-800 text-slate-100" 
                      : "bg-slate-900/30 border-slate-800/50"
                  }`}>
                    <h4 className="text-[10px] font-bold text-slate-500 mb-1">
                      {isUser ? "Station Operator" : "AI Grid Copilot"}
                    </h4>
                    <div className="space-y-1">
                      {renderMarkdown(msg.content)}
                    </div>
                  </div>
                </div>
              );
            })}

            {/* Loading / Typing indicator */}
            {loading && (
              <div className="flex items-start gap-3 max-w-3xl">
                <div className="w-8 h-8 rounded-lg bg-cyan-950 border border-cyan-800 flex items-center justify-center text-cyan-400 font-bold text-sm flex-shrink-0">
                  AI
                </div>
                <div className="bg-slate-900/20 border border-slate-800/30 rounded-lg p-3.5 flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "0ms" }}></span>
                  <span className="w-2 h-2 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "150ms" }}></span>
                  <span className="w-2 h-2 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "300ms" }}></span>
                </div>
              </div>
            )}
            
            <div ref={chatEndRef} />
          </div>

          {/* Quick Prompts & Inputs */}
          <div className="p-4 border-t border-slate-800 bg-slate-950/40">
            
            {/* Predefined Quick Replies */}
            {messages.length === 0 && (
              <div className="mb-4">
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider block mb-2">Predefined SCADA Diagnostic Queries</span>
                <div className="flex flex-col gap-2">
                  {quickPrompts.map((p, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSend(p.en)}
                      className="text-left text-xs bg-slate-900/60 hover:bg-slate-900 hover:border-slate-700 text-cyan-400/90 hover:text-cyan-300 border border-slate-800 rounded-lg px-3.5 py-2 transition-all flex justify-between items-center gap-4"
                    >
                      <span className="font-semibold text-slate-300">{p.en}</span>
                      <span className="text-slate-500 text-[11px] font-medium" dir="rtl">{p.ar}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Input field */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend(input);
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about load warnings, AC limits, or query outage forecast..."
                disabled={loading}
                className="flex-grow bg-slate-900/80 border border-slate-850 rounded-lg px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-600 disabled:opacity-50"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg px-5 py-2.5 text-sm font-semibold tracking-wide transition-colors flex items-center justify-center gap-1.5 disabled:opacity-40"
              >
                <span>Transmit</span>
                <svg className="w-4 h-4 transform rotate-90" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                </svg>
              </button>
            </form>
          </div>

        </div>

      </div>
      
    </div>
  );
}
