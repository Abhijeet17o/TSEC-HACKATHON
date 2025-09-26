import React, { useState, useEffect, useRef } from 'react';
import { Send, Bot, User, MessageCircle, Trash2, Download, Copy, ThumbsUp, ThumbsDown } from 'lucide-react';
import { apiService } from '../utils/api';
import toast from 'react-hot-toast';

const ResearchAI = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const exampleQuestions = [
    "What's the current sentiment trend for technology stocks?",
    "How do cryptocurrency discussions correlate with market movements?",
    "What are the key factors driving negative sentiment in finance?",
    "Can you analyze the sentiment around recent political events?",
    "What industries show the most positive sentiment this week?"
  ];

  useEffect(() => {
    // Initialize a new chat session
    initializeSession();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const initializeSession = async () => {
    try {
      const response = await apiService.createChatSession();
      setSessionId(response.data.session_id);
      
      // Add welcome message
      setMessages([{
        id: 'welcome',
        content: "Hello! I'm your AI research assistant for market sentiment analysis. I can help you understand sentiment trends, analyze market patterns, and provide insights based on real-time data. What would you like to explore?",
        isBot: true,
        timestamp: new Date().toISOString()
      }]);
    } catch (error) {
      console.error('Failed to initialize session:', error);
      toast.error('Failed to initialize chat session');
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || loading || !sessionId) return;

    const userMessage = {
      id: Date.now().toString(),
      content: inputMessage.trim(),
      isBot: false,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setLoading(true);

    try {
      const response = await apiService.sendChatMessage(sessionId, userMessage.content);
      
      const botMessage = {
        id: (Date.now() + 1).toString(),
        content: response.data.response,
        isBot: true,
        timestamp: new Date().toISOString(),
        sources: response.data.sources || []
      };

      setMessages(prev => [...prev, botMessage]);
    } catch (error) {
      console.error('Failed to send message:', error);
      toast.error('Failed to send message');
      
      const errorMessage = {
        id: (Date.now() + 1).toString(),
        content: "I'm sorry, I encountered an error while processing your request. Please try again or rephrase your question.",
        isBot: true,
        timestamp: new Date().toISOString(),
        isError: true
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleExampleClick = (question) => {
    setInputMessage(question);
    inputRef.current?.focus();
  };

  const clearChat = () => {
    setMessages([]);
    initializeSession();
    toast.success('Chat cleared');
  };

  const copyMessage = (content) => {
    navigator.clipboard.writeText(content);
    toast.success('Message copied to clipboard');
  };

  const exportChat = () => {
    const chatHistory = messages.map(msg => ({
      timestamp: msg.timestamp,
      sender: msg.isBot ? 'AI Assistant' : 'User',
      message: msg.content
    }));

    const blob = new Blob([JSON.stringify(chatHistory, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sentiment-chat-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success('Chat exported successfully');
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="flex flex-col h-full max-h-screen">
      {/* Header */}
      <div className="flex justify-between items-center p-4 border-b bg-white">
        <div className="flex items-center space-x-3">
          <Bot className="w-6 h-6 text-primary-600" />
          <div>
            <h2 className="text-xl font-bold text-gray-900">Research AI Assistant</h2>
            <p className="text-sm text-gray-600">Ask questions about market sentiment and trends</p>
          </div>
        </div>
        
        <div className="flex space-x-2">
          <button
            onClick={exportChat}
            className="btn-secondary flex items-center space-x-2"
            disabled={messages.length === 0}
          >
            <Download className="w-4 h-4" />
            <span>Export</span>
          </button>
          <button
            onClick={clearChat}
            className="btn-secondary flex items-center space-x-2 text-danger-600"
            disabled={messages.length === 0}
          >
            <Trash2 className="w-4 h-4" />
            <span>Clear</span>
          </button>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50">
        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.isBot ? 'justify-start' : 'justify-end'} space-x-2`}
          >
            {message.isBot && (
              <div className="w-8 h-8 rounded-full bg-primary-600 flex items-center justify-center flex-shrink-0">
                <Bot className="w-4 h-4 text-white" />
              </div>
            )}
            
            <div className={`max-w-3xl ${message.isBot ? 'bg-white' : 'bg-primary-600'} rounded-lg p-4 shadow-sm`}>
              <div className={`${message.isBot ? 'text-gray-900' : 'text-white'} whitespace-pre-wrap`}>
                {message.content}
              </div>
              
              {message.sources && message.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-200">
                  <p className="text-xs font-medium text-gray-600 mb-2">Sources:</p>
                  <div className="space-y-1">
                    {message.sources.map((source, index) => (
                      <div key={index} className="text-xs text-gray-500 bg-gray-100 rounded p-2">
                        {source}
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              <div className="flex justify-between items-center mt-2">
                <span className={`text-xs ${message.isBot ? 'text-gray-500' : 'text-primary-200'}`}>
                  {formatTimestamp(message.timestamp)}
                </span>
                
                {message.isBot && (
                  <div className="flex space-x-2">
                    <button
                      onClick={() => copyMessage(message.content)}
                      className="text-gray-400 hover:text-gray-600 transition-colors"
                      title="Copy message"
                    >
                      <Copy className="w-3 h-3" />
                    </button>
                    <button className="text-gray-400 hover:text-green-600 transition-colors" title="Helpful">
                      <ThumbsUp className="w-3 h-3" />
                    </button>
                    <button className="text-gray-400 hover:text-red-600 transition-colors" title="Not helpful">
                      <ThumbsDown className="w-3 h-3" />
                    </button>
                  </div>
                )}
              </div>
            </div>
            
            {!message.isBot && (
              <div className="w-8 h-8 rounded-full bg-gray-600 flex items-center justify-center flex-shrink-0">
                <User className="w-4 h-4 text-white" />
              </div>
            )}
          </div>
        ))}
        
        {loading && (
          <div className="flex justify-start space-x-2">
            <div className="w-8 h-8 rounded-full bg-primary-600 flex items-center justify-center flex-shrink-0">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <div className="bg-white rounded-lg p-4 shadow-sm">
              <div className="flex space-x-1">
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Example Questions */}
      {messages.length <= 1 && (
        <div className="p-4 bg-white border-t">
          <h3 className="text-sm font-medium text-gray-700 mb-3">Try asking:</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {exampleQuestions.map((question, index) => (
              <button
                key={index}
                onClick={() => handleExampleClick(question)}
                className="text-left p-3 rounded-lg border border-gray-200 hover:bg-gray-50 hover:border-primary-300 transition-colors text-sm text-gray-600"
              >
                <MessageCircle className="w-4 h-4 inline mr-2 text-primary-500" />
                {question}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input Area */}
      <div className="p-4 bg-white border-t">
        <div className="flex space-x-2">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask about market sentiment, trends, or analysis..."
              className="w-full p-3 pr-12 border border-gray-300 rounded-lg resize-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              rows="1"
              style={{
                minHeight: '44px',
                maxHeight: '120px',
                resize: 'none'
              }}
              onInput={(e) => {
                e.target.style.height = 'auto';
                e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
              }}
            />
          </div>
          
          <button
            onClick={handleSendMessage}
            disabled={!inputMessage.trim() || loading || !sessionId}
            className="btn-primary flex items-center space-x-2 px-4 py-3"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default ResearchAI;