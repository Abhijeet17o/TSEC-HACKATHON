import React, { useState, useEffect } from 'react';
import { Calendar, TrendingUp, MessageSquare, Eye, Share2, BookOpen, Clock, Tag, Star, ExternalLink } from 'lucide-react';
import { apiService } from '../utils/api';
import toast from 'react-hot-toast';

const DailyDigest = () => {
  const [digests, setDigests] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [expandedDigest, setExpandedDigest] = useState(null);

  useEffect(() => {
    fetchDailyDigests();
  }, [selectedDate]);

  const fetchDailyDigests = async () => {
    setLoading(true);
    try {
      const response = await apiService.getDailyDigest(selectedDate);
      if (response.data.success) {
        setDigests(Array.isArray(response.data.digests) ? response.data.digests : [response.data.digests]);
      } else {
        setDigests([]);
      }
    } catch (error) {
      console.error('Failed to fetch daily digests:', error);
      toast.error('Failed to fetch daily digests');
      setDigests([]);
    } finally {
      setLoading(false);
    }
  };

  const generateDigest = async () => {
    setLoading(true);
    try {
      await apiService.generateDailyDigest();
      toast.success('Daily digest generated successfully');
      fetchDailyDigests();
    } catch (error) {
      console.error('Failed to generate digest:', error);
      toast.error('Failed to generate digest');
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  };

  const getSentimentColor = (sentiment) => {
    switch (sentiment) {
      case 'positive':
        return 'text-success-600 bg-success-50';
      case 'negative':
        return 'text-danger-600 bg-danger-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  };

  const getSentimentIcon = (sentiment) => {
    switch (sentiment) {
      case 'positive':
        return <TrendingUp className="w-4 h-4" />;
      case 'negative':
        return <TrendingUp className="w-4 h-4 transform rotate-180" />;
      default:
        return <MessageSquare className="w-4 h-4" />;
    }
  };

  const shareDigest = (digest) => {
    const shareText = `Market Sentiment Digest - ${formatDate(digest.date)}\n\nOverall Sentiment: ${digest.overall_sentiment}\n\n${digest.summary}`;
    
    if (navigator.share) {
      navigator.share({
        title: 'Market Sentiment Digest',
        text: shareText,
        url: window.location.href
      });
    } else {
      navigator.clipboard.writeText(shareText);
      toast.success('Digest copied to clipboard');
    }
  };

  const parseSummaryContent = (summary) => {
    if (!summary) return { sections: [], keyPoints: [] };
    
    // Try to parse structured content
    const lines = summary.split('\n').filter(line => line.trim());
    const sections = [];
    const keyPoints = [];
    
    let currentSection = null;
    
    lines.forEach(line => {
      const trimmedLine = line.trim();
      
      // Check for section headers (lines that end with ':' or are in title case)
      if (trimmedLine.endsWith(':') || (trimmedLine.length > 0 && trimmedLine[0] === trimmedLine[0].toUpperCase())) {
        if (currentSection) {
          sections.push(currentSection);
        }
        currentSection = {
          title: trimmedLine.replace(':', ''),
          content: []
        };
      } else if (currentSection && trimmedLine.length > 0) {
        currentSection.content.push(trimmedLine);
      } else if (trimmedLine.startsWith('•') || trimmedLine.startsWith('-') || trimmedLine.startsWith('*')) {
        keyPoints.push(trimmedLine.replace(/^[•\-*]\s*/, ''));
      }
    });
    
    if (currentSection) {
      sections.push(currentSection);
    }
    
    return { sections, keyPoints };
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Daily Digest</h2>
          <p className="text-gray-600">Comprehensive market sentiment summaries</p>
        </div>
        
        <div className="flex space-x-4">
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2"
          />
          <button
            onClick={generateDigest}
            disabled={loading}
            className="btn-primary flex items-center space-x-2"
          >
            <BookOpen className="w-4 h-4" />
            <span>Generate Digest</span>
          </button>
        </div>
      </div>

      {/* Digest Content */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto mb-2"></div>
            <p className="text-gray-600">Loading daily digest...</p>
          </div>
        </div>
      ) : digests.length === 0 ? (
        <div className="card text-center py-12">
          <BookOpen className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No digest available</h3>
          <p className="text-gray-600 mb-4">
            No daily digest found for {formatDate(selectedDate)}. Generate one to get started.
          </p>
          <button
            onClick={generateDigest}
            className="btn-primary"
          >
            Generate Daily Digest
          </button>
        </div>
      ) : (
        <div className="space-y-6">
          {digests.map((digest, index) => {
            const { sections, keyPoints } = parseSummaryContent(digest.summary);
            const isExpanded = expandedDigest === digest.id;
            
            return (
              <div key={digest.id || index} className="card">
                {/* Digest Header */}
                <div className="flex justify-between items-start mb-6">
                  <div>
                    <div className="flex items-center space-x-2 mb-2">
                      <Calendar className="w-5 h-5 text-primary-600" />
                      <h3 className="text-xl font-bold text-gray-900">
                        {formatDate(digest.date)}
                      </h3>
                    </div>
                    
                    <div className="flex items-center space-x-4">
                      <div className={`flex items-center space-x-1 px-3 py-1 rounded-full ${getSentimentColor(digest.overall_sentiment)}`}>
                        {getSentimentIcon(digest.overall_sentiment)}
                        <span className="font-medium capitalize">
                          {digest.overall_sentiment || 'Neutral'} Sentiment
                        </span>
                      </div>
                      
                      <div className="flex items-center space-x-1 text-gray-600">
                        <Eye className="w-4 h-4" />
                        <span className="text-sm">{digest.post_count || 0} posts analyzed</span>
                      </div>
                      
                      <div className="flex items-center space-x-1 text-gray-600">
                        <Clock className="w-4 h-4" />
                        <span className="text-sm">
                          {new Date(digest.created_at || digest.date).toLocaleTimeString()}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex space-x-2">
                    <button
                      onClick={() => shareDigest(digest)}
                      className="btn-secondary flex items-center space-x-2"
                    >
                      <Share2 className="w-4 h-4" />
                      <span>Share</span>
                    </button>
                    
                    <button
                      onClick={() => setExpandedDigest(isExpanded ? null : digest.id)}
                      className="btn-secondary"
                    >
                      {isExpanded ? 'Collapse' : 'Expand'}
                    </button>
                  </div>
                </div>

                {/* Quick Summary */}
                <div className="mb-6">
                  <h4 className="text-lg font-semibold mb-3">Executive Summary</h4>
                  <div className="bg-gray-50 rounded-lg p-4">
                    <p className="text-gray-700 leading-relaxed">
                      {digest.summary?.split('\n')[0] || 'No summary available'}
                    </p>
                  </div>
                </div>

                {/* Key Points */}
                {keyPoints.length > 0 && (
                  <div className="mb-6">
                    <h4 className="text-lg font-semibold mb-3 flex items-center">
                      <Star className="w-5 h-5 text-yellow-500 mr-2" />
                      Key Highlights
                    </h4>
                    <ul className="space-y-2">
                      {keyPoints.slice(0, isExpanded ? keyPoints.length : 3).map((point, idx) => (
                        <li key={idx} className="flex items-start space-x-2">
                          <div className="w-2 h-2 bg-primary-600 rounded-full mt-2 flex-shrink-0"></div>
                          <span className="text-gray-700">{point}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Category Breakdown */}
                {digest.category_data && (
                  <div className="mb-6">
                    <h4 className="text-lg font-semibold mb-3 flex items-center">
                      <Tag className="w-5 h-5 text-blue-500 mr-2" />
                      Category Breakdown
                    </h4>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                      {Object.entries(digest.category_data).map(([category, data]) => (
                        <div key={category} className="bg-gray-50 rounded-lg p-3">
                          <h5 className="font-medium text-gray-900 capitalize mb-1">
                            {category}
                          </h5>
                          <div className="text-sm text-gray-600">
                            <p>{data.post_count || 0} posts</p>
                            <p className={`font-medium ${getSentimentColor(data.sentiment).split(' ')[0]}`}>
                              {data.sentiment_score ? `${(data.sentiment_score * 100).toFixed(1)}%` : 'N/A'}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Detailed Sections */}
                {isExpanded && sections.length > 0 && (
                  <div className="mb-6">
                    <h4 className="text-lg font-semibold mb-3">Detailed Analysis</h4>
                    <div className="space-y-4">
                      {sections.map((section, idx) => (
                        <div key={idx} className="border-l-4 border-primary-500 pl-4">
                          <h5 className="font-semibold text-gray-900 mb-2">{section.title}</h5>
                          <div className="space-y-2">
                            {section.content.map((paragraph, pIdx) => (
                              <p key={pIdx} className="text-gray-700 leading-relaxed">
                                {paragraph}
                              </p>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Actions */}
                <div className="flex justify-between items-center pt-4 border-t">
                  <div className="text-sm text-gray-500">
                    Generated {new Date(digest.created_at || digest.date).toLocaleString()}
                  </div>
                  
                  <div className="flex space-x-2">
                    <button
                      onClick={() => window.open(`/api/digest/${digest.id}/export`, '_blank')}
                      className="text-primary-600 hover:text-primary-700 text-sm flex items-center space-x-1"
                    >
                      <ExternalLink className="w-4 h-4" />
                      <span>Export PDF</span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Historical Digests */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Recent Digests</h3>
        <div className="space-y-2">
          {Array.from({ length: 7 }, (_, i) => {
            const date = new Date();
            date.setDate(date.getDate() - i);
            const dateString = date.toISOString().split('T')[0];
            
            return (
              <button
                key={dateString}
                onClick={() => setSelectedDate(dateString)}
                className={`w-full text-left p-3 rounded-lg border transition-colors ${
                  selectedDate === dateString
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:bg-gray-50'
                }`}
              >
                <div className="flex justify-between items-center">
                  <span className="font-medium text-gray-900">
                    {formatDate(dateString)}
                  </span>
                  {selectedDate === dateString && (
                    <div className="w-2 h-2 bg-primary-600 rounded-full"></div>
                  )}
                </div>
                <span className="text-sm text-gray-600">
                  {i === 0 ? 'Today' : i === 1 ? 'Yesterday' : `${i} days ago`}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default DailyDigest;