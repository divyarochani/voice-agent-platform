import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ProgressBar } from '../components/ui/ProgressBar';
import { 
  questionnaireService, 
  BusinessAnswer, 
  BusinessQuestion,
  BusinessQuestionnaireResponse 
} from '../services/questionnaire.service';

export const KnowYourBusinessPage: React.FC = () => {
  const navigate = useNavigate();
  const [questions, setQuestions] = useState<BusinessQuestion[]>([]);
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [answers, setAnswers] = useState<BusinessAnswer[]>([]);
  const [currentAnswer, setCurrentAnswer] = useState('');
  const [isCompleted, setIsCompleted] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<BusinessQuestionnaireResponse | null>(null);

  useEffect(() => {
    loadQuestions();
  }, []);

  const loadQuestions = async () => {
    try {
      const fetchedQuestions = await questionnaireService.getQuestions();
      setQuestions(fetchedQuestions);
      
      // Check if user already has a questionnaire
      const existingQuestionnaire = await questionnaireService.getUserQuestionnaire();
      if (existingQuestionnaire) {
        setAnswers(existingQuestionnaire.answers);
        setAnalysisResult(existingQuestionnaire);
        setIsCompleted(true);
      }
    } catch (error) {
      console.error('Error loading questions:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const progress = questions.length > 0 ? ((currentQuestion + 1) / questions.length) * 100 : 0;

  const handleAnswerChange = (value: string) => {
    setCurrentAnswer(value);
  };

  const handleNext = () => {
    if (currentAnswer.trim()) {
      const newAnswer: BusinessAnswer = {
        questionId: questions[currentQuestion].id,
        answer: currentAnswer.trim()
      };

      const updatedAnswers = [...answers];
      const existingIndex = updatedAnswers.findIndex(a => a.questionId === newAnswer.questionId);
      
      if (existingIndex >= 0) {
        updatedAnswers[existingIndex] = newAnswer;
      } else {
        updatedAnswers.push(newAnswer);
      }

      setAnswers(updatedAnswers);

      if (currentQuestion < questions.length - 1) {
        setCurrentQuestion(currentQuestion + 1);
        // Load existing answer if going back
        const nextQuestionAnswer = updatedAnswers.find(a => a.questionId === questions[currentQuestion + 1].id);
        setCurrentAnswer(nextQuestionAnswer?.answer || '');
      } else {
        handleSubmit(updatedAnswers);
      }
    }
  };

  const handlePrevious = () => {
    if (currentQuestion > 0) {
      setCurrentQuestion(currentQuestion - 1);
      const prevAnswer = answers.find(a => a.questionId === questions[currentQuestion - 1].id);
      setCurrentAnswer(prevAnswer?.answer || '');
    }
  };

  const handleSubmit = async (finalAnswers?: BusinessAnswer[]) => {
    const answersToSubmit = finalAnswers || answers;
    setIsSubmitting(true);

    try {
      const result = await questionnaireService.submitQuestionnaire({
        answers: answersToSubmit
      });
      
      setAnalysisResult(result);
      setIsCompleted(true);
    } catch (error) {
      console.error('Error submitting questionnaire:', error);
      alert('There was an error saving your profile. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 py-8 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading questions...</p>
        </div>
      </div>
    );
  }

  if (isCompleted && analysisResult) {
    return (
      <div className="min-h-screen bg-gray-50 py-8">
        <div className="max-w-4xl mx-auto px-4">
          <Card className="p-8 text-center mb-6">
            <div className="mb-6">
              <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
              </div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">Profile Complete!</h1>
              <p className="text-gray-600 mb-6">
                Thank you for sharing your business insights. Our AI has analyzed your responses 
                and generated personalized recommendations.
              </p>
            </div>

            <div className="flex gap-4 justify-center mb-6">
              <Button 
                onClick={() => navigate('/dashboard')}
                className="bg-blue-600 hover:bg-blue-700"
              >
                Go to Dashboard
              </Button>
              <Button 
                onClick={() => navigate('/agents/new')}
                variant="ghost"
              >
                Create Your First Agent
              </Button>
            </div>
          </Card>

          {/* AI Analysis Results */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Business Analysis</h3>
              <div className="space-y-3">
                <div>
                  <span className="text-sm font-medium text-gray-500">Industry:</span>
                  <p className="text-gray-900 capitalize">
                    {analysisResult.industryCategory || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-500">Business Size:</span>
                  <p className="text-gray-900 capitalize">
                    {analysisResult.businessSizeEstimate || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-500">Sales Maturity:</span>
                  <p className="text-gray-900 capitalize">
                    {analysisResult.salesMaturity || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-500">Automation Readiness:</span>
                  <p className="text-gray-900 capitalize">
                    {analysisResult.automationReadiness || 'Not specified'}
                  </p>
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-500">Estimated Monthly Leads:</span>
                  <p className="text-gray-900">
                    {analysisResult.estimatedMonthlyLeads || 'Not specified'}
                  </p>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">SWOT Analysis</h3>
              
              {/* Strengths */}
              <div className="mb-4">
                <h4 className="text-sm font-semibold text-green-700 mb-2 flex items-center gap-2">
                  <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                  Strengths
                </h4>
                <div className="space-y-1">
                  {analysisResult.swotStrengths && analysisResult.swotStrengths.length > 0 ? (
                    analysisResult.swotStrengths.map((strength, index) => (
                      <div key={index} className="flex items-start gap-2">
                        <div className="w-1.5 h-1.5 bg-green-400 rounded-full mt-2 flex-shrink-0"></div>
                        <span className="text-sm text-gray-700">{strength}</span>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-gray-500 italic">No strengths identified</p>
                  )}
                </div>
              </div>

              {/* Weaknesses */}
              <div className="mb-4">
                <h4 className="text-sm font-semibold text-red-700 mb-2 flex items-center gap-2">
                  <div className="w-3 h-3 bg-red-500 rounded-full"></div>
                  Weaknesses
                </h4>
                <div className="space-y-1">
                  {analysisResult.swotWeaknesses && analysisResult.swotWeaknesses.length > 0 ? (
                    analysisResult.swotWeaknesses.map((weakness, index) => (
                      <div key={index} className="flex items-start gap-2">
                        <div className="w-1.5 h-1.5 bg-red-400 rounded-full mt-2 flex-shrink-0"></div>
                        <span className="text-sm text-gray-700">{weakness}</span>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-gray-500 italic">No weaknesses identified</p>
                  )}
                </div>
              </div>

              {/* Opportunities */}
              <div className="mb-4">
                <h4 className="text-sm font-semibold text-blue-700 mb-2 flex items-center gap-2">
                  <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
                  Opportunities
                </h4>
                <div className="space-y-1">
                  {analysisResult.swotOpportunities && analysisResult.swotOpportunities.length > 0 ? (
                    analysisResult.swotOpportunities.map((opportunity, index) => (
                      <div key={index} className="flex items-start gap-2">
                        <div className="w-1.5 h-1.5 bg-blue-400 rounded-full mt-2 flex-shrink-0"></div>
                        <span className="text-sm text-gray-700">{opportunity}</span>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-gray-500 italic">No opportunities identified</p>
                  )}
                </div>
              </div>

              {/* Threats */}
              <div>
                <h4 className="text-sm font-semibold text-orange-700 mb-2 flex items-center gap-2">
                  <div className="w-3 h-3 bg-orange-500 rounded-full"></div>
                  Threats
                </h4>
                <div className="space-y-1">
                  {analysisResult.swotThreats && analysisResult.swotThreats.length > 0 ? (
                    analysisResult.swotThreats.map((threat, index) => (
                      <div key={index} className="flex items-start gap-2">
                        <div className="w-1.5 h-1.5 bg-orange-400 rounded-full mt-2 flex-shrink-0"></div>
                        <span className="text-sm text-gray-700">{threat}</span>
                      </div>
                    ))
                  ) : (
                    <p className="text-sm text-gray-500 italic">No threats identified</p>
                  )}
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Key Challenges</h3>
              <div className="space-y-2">
                {analysisResult.keyChallenges && analysisResult.keyChallenges.length > 0 ? (
                  analysisResult.keyChallenges.map((challenge, index) => (
                    <div key={index} className="flex items-center gap-2">
                      <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                      <span className="text-gray-900">{challenge}</span>
                    </div>
                  ))
                ) : (
                  <p className="text-gray-500 italic">No challenges identified</p>
                )}
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Value Propositions</h3>
              <div className="space-y-2">
                {analysisResult.keyValuePropositions && analysisResult.keyValuePropositions.length > 0 ? (
                  analysisResult.keyValuePropositions.map((value, index) => (
                    <div key={index} className="flex items-center gap-2">
                      <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                      <span className="text-gray-900">{value}</span>
                    </div>
                  ))
                ) : (
                  <p className="text-gray-500 italic">No value propositions available</p>
                )}
              </div>
            </Card>

            {analysisResult.competitiveAdvantages && analysisResult.competitiveAdvantages.length > 0 && (
              <Card className="p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Competitive Advantages</h3>
                <div className="space-y-2">
                  {analysisResult.competitiveAdvantages.map((advantage, index) => (
                    <div key={index} className="flex items-center gap-2">
                      <div className="w-2 h-2 bg-purple-500 rounded-full"></div>
                      <span className="text-gray-900">{advantage}</span>
                    </div>
                  ))}
                </div>
              </Card>
            )}
          </div>

          {analysisResult.targetMarketSummary && (
            <Card className="p-6 mt-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Target Market Summary</h3>
              <p className="text-gray-700">{analysisResult.targetMarketSummary}</p>
            </Card>
          )}

          {analysisResult.automationReadiness && (
            <Card className="p-6 mt-6 bg-blue-50 border-blue-200">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Automation Readiness Assessment</h3>
              <div className="flex items-center gap-3 mb-3">
                <div className={`px-3 py-1 rounded-full text-sm font-medium ${
                  analysisResult.automationReadiness === 'high' ? 'bg-green-100 text-green-800' :
                  analysisResult.automationReadiness === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
                }`}>
                  {analysisResult.automationReadiness.toUpperCase()} READINESS
                </div>
              </div>
              <p className="text-gray-700">
                {questionnaireService.getAutomationReadinessDescription(analysisResult.automationReadiness)}
              </p>
            </Card>
          )}
        </div>
      </div>
    );
  }

  const currentQ = questions[currentQuestion];

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-4xl mx-auto px-4">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Know Your Business</h1>
          <p className="text-gray-600 mb-6">
            Help us understand your business so we can create the perfect AI agents for your needs
          </p>
          <ProgressBar value={progress} className="max-w-md mx-auto" />
          <p className="text-sm text-gray-500 mt-2">
            Question {currentQuestion + 1} of {questions.length}
          </p>
        </div>

        {/* Question Card */}
        <Card className="p-8 mb-6">
          <div className="mb-6">
            <div className="text-sm font-medium text-blue-600 mb-2">{currentQ.category}</div>
            <h2 className="text-xl font-semibold text-gray-900 mb-4">{currentQ.question}</h2>
            
            <textarea
              value={currentAnswer}
              onChange={(e) => handleAnswerChange(e.target.value)}
              placeholder={currentQ.placeholder}
              className="w-full p-4 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
              rows={4}
              autoFocus
              disabled={isSubmitting}
            />
          </div>

          {/* Navigation */}
          <div className="flex justify-between items-center">
            <Button
              onClick={handlePrevious}
              disabled={currentQuestion === 0 || isSubmitting}
              variant="ghost"
              className="flex items-center gap-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
              Previous
            </Button>

            <div className="text-sm text-gray-500">
              {answers.length} of {questions.length} answered
            </div>

            {currentQuestion === questions.length - 1 ? (
              <Button
                onClick={() => handleSubmit()}
                disabled={!currentAnswer.trim() || isSubmitting}
                className="bg-green-600 hover:bg-green-700 flex items-center gap-2"
              >
                {isSubmitting ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                    Analyzing...
                  </>
                ) : (
                  <>
                    Complete Profile
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </>
                )}
              </Button>
            ) : (
              <Button
                onClick={handleNext}
                disabled={!currentAnswer.trim() || isSubmitting}
                className="bg-blue-600 hover:bg-blue-700 flex items-center gap-2"
              >
                Next
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </Button>
            )}
          </div>
        </Card>

        {/* Progress Overview */}
        <Card className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Question Categories</h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            {Array.from(new Set(questions.map(q => q.category))).map((category) => {
              const categoryQuestions = questions.filter(q => q.category === category);
              const answeredInCategory = answers.filter(a => 
                categoryQuestions.some(q => q.id === a.questionId)
              ).length;
              
              return (
                <div key={category} className="text-center">
                  <div className={`w-8 h-8 rounded-full mx-auto mb-2 flex items-center justify-center text-sm font-medium ${
                    answeredInCategory === categoryQuestions.length 
                      ? 'bg-green-100 text-green-600' 
                      : answeredInCategory > 0 
                        ? 'bg-blue-100 text-blue-600'
                        : 'bg-gray-100 text-gray-400'
                  }`}>
                    {answeredInCategory}/{categoryQuestions.length}
                  </div>
                  <div className="text-xs text-gray-600">{category}</div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>
    </div>
  );
};