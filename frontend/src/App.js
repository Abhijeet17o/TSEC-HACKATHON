import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';

// Components
import Navigation from './components/Navigation';
import Insights from './pages/Insights';
import ResearchAI from './pages/ResearchAI';
import DailyDigest from './pages/DailyDigest';

function App() {
  const [activeTab, setActiveTab] = useState('insights');

  return (
    <div className="min-h-screen bg-gray-50">
      <Toaster position="top-right" />
      
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
                  <span className="text-white font-bold text-sm">S</span>
                </div>
                <h1 className="text-2xl font-bold text-gray-900">SentimentScope</h1>
              </div>
              <span className="text-sm text-gray-500 bg-gray-100 px-2 py-1 rounded">
                Market Sentiment Forecasting
              </span>
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="text-sm text-gray-500">
                AI-Powered Analysis
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <Navigation activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'insights' && <Insights />}
        {activeTab === 'research' && <ResearchAI />}
        {activeTab === 'digest' && <DailyDigest />}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex justify-between items-center">
            <p className="text-sm text-gray-500">
              © 2025 SentimentScope. Powered by Agentic AI.
            </p>
            <div className="flex space-x-4 text-sm text-gray-500">
              <span>LangChain</span>
              <span>•</span>
              <span>HuggingFace</span>
              <span>•</span>
              <span>Prophet</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;