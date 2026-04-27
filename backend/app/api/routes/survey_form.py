"""
Public survey form routes (no authentication needed)
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from app.core.database import get_db
from bson import ObjectId
from datetime import datetime
from typing import Dict, Any

router = APIRouter(prefix="/survey", tags=["survey-form"])

@router.get("/form/{survey_id}", response_class=HTMLResponse)
async def get_survey_form(survey_id: str, request: Request):
    """Display survey form to customer"""
    
    from app.core.database import get_db
    db = get_db()
    
    if db is None:
        return "<h1>Service Unavailable</h1>"
    
    try:
        # Get survey template
        template = await db.survey_templates.find_one({"_id": ObjectId(survey_id)})
        
        if not template:
            return "<h1>Survey Not Found</h1>"
        
        business_name = template.get("business_name", "Our Business")
        questions = template.get("questions", [])
        
        # Generate HTML form
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Customer Feedback - {business_name}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: #f8fafc;
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 700px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        
        .header {{
            background: white;
            border-bottom: 1px solid #e5e7eb;
            padding: 32px 40px;
        }}
        
        .header h1 {{
            font-size: 24px;
            color: #111827;
            margin-bottom: 8px;
            font-weight: 600;
        }}
        
        .header p {{
            color: #6b7280;
            font-size: 15px;
        }}
        
        .form-content {{
            padding: 32px 40px;
        }}
        
        .intro-text {{
            color: #6b7280;
            font-size: 14px;
            margin-bottom: 32px;
            line-height: 1.6;
        }}
        
        .question {{
            margin-bottom: 32px;
        }}
        
        .question-label {{
            display: block;
            font-size: 15px;
            font-weight: 500;
            color: #111827;
            margin-bottom: 10px;
        }}
        
        .question-number {{
            display: inline-block;
            background: #f3f4f6;
            color: #6b7280;
            width: 24px;
            height: 24px;
            border-radius: 6px;
            text-align: center;
            line-height: 24px;
            font-size: 13px;
            margin-right: 8px;
            font-weight: 600;
        }}
        
        input[type="text"],
        input[type="email"],
        textarea,
        select {{
            width: 100%;
            padding: 10px 14px;
            border: 1px solid #d1d5db;
            border-radius: 8px;
            font-size: 14px;
            transition: all 0.2s;
            font-family: inherit;
            color: #111827;
        }}
        
        input:focus,
        textarea:focus,
        select:focus {{
            outline: none;
            border-color: #3b82f6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
        }}
        
        textarea {{
            min-height: 100px;
            resize: vertical;
        }}
        
        .rating-group {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }}
        
        .rating-option {{
            position: relative;
        }}
        
        .rating-option input[type="radio"] {{
            position: absolute;
            opacity: 0;
        }}
        
        .rating-option label {{
            display: block;
            padding: 10px 18px;
            border: 1px solid #d1d5db;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s;
            font-weight: 500;
            font-size: 14px;
            color: #374151;
            background: white;
        }}
        
        .rating-option input[type="radio"]:checked + label {{
            background: #3b82f6;
            color: white;
            border-color: #3b82f6;
        }}
        
        .rating-option label:hover {{
            border-color: #3b82f6;
            background: #eff6ff;
        }}
        
        .rating-option input[type="radio"]:checked + label:hover {{
            background: #2563eb;
        }}
        
        .submit-btn {{
            width: 100%;
            padding: 12px;
            background: #3b82f6;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            margin-top: 24px;
        }}
        
        .submit-btn:hover {{
            background: #2563eb;
        }}
        
        .submit-btn:active {{
            transform: scale(0.98);
        }}
        
        .success-message {{
            display: none;
            text-align: center;
            padding: 60px 40px;
        }}
        
        .success-message.show {{
            display: block;
        }}
        
        .success-icon {{
            font-size: 64px;
            margin-bottom: 20px;
        }}
        
        .success-message h2 {{
            color: #111827;
            font-size: 24px;
            margin-bottom: 12px;
        }}
        
        .success-message p {{
            color: #6b7280;
            font-size: 15px;
            line-height: 1.6;
        }}
        
        .footer {{
            text-align: center;
            padding: 20px;
            color: #9ca3af;
            font-size: 13px;
            border-top: 1px solid #e5e7eb;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📋 Customer Feedback Survey</h1>
            <p>{business_name}</p>
        </div>
        
        <div class="form-content" id="formContent">
            <p class="intro-text">
                Thank you for your interest! We value your feedback and would love to hear about your experience. 
                This survey takes just 2 minutes to complete.
            </p>
            
            <form id="surveyForm">
                <input type="hidden" name="survey_id" value="{survey_id}">
                
                <div class="question">
                    <label class="question-label">
                        <span class="question-number">📧</span>
                        Your Email Address
                    </label>
                    <input type="email" name="email" required placeholder="your@email.com">
                </div>
"""
        
        # Add questions
        for i, q in enumerate(questions, 1):
            question_text = q.get('question', '')
            question_type = q.get('type', 'text')
            
            html += f"""
                <div class="question">
                    <label class="question-label">
                        <span class="question-number">{i}</span>
                        {question_text}
                    </label>
"""
            
            if question_type == 'rating':
                html += f"""
                    <div class="rating-group">
"""
                for rating in range(1, 6):
                    html += f"""
                        <div class="rating-option">
                            <input type="radio" id="q{i}_r{rating}" name="question_{i}" value="{rating}" required>
                            <label for="q{i}_r{rating}">{rating}</label>
                        </div>
"""
                html += """
                    </div>
"""
            else:
                html += f"""
                    <textarea name="question_{i}" required placeholder="Your answer..."></textarea>
"""
            
            html += """
                </div>
"""
        
        html += f"""
                <button type="submit" class="submit-btn">Submit Feedback</button>
            </form>
        </div>
        
        <div class="success-message" id="successMessage">
            <div class="success-icon">✅</div>
            <h2>Thank You!</h2>
            <p>Your feedback has been submitted successfully.</p>
            <p style="margin-top: 16px;">We appreciate your time and input!</p>
        </div>
        
        <div class="footer">
            <p>© 2024 {business_name}. Powered by AI Voice Calling Platform</p>
        </div>
    </div>
    
    <script>
        document.getElementById('surveyForm').addEventListener('submit', async (e) => {{
            e.preventDefault();
            
            const formData = new FormData(e.target);
            const data = {{}};
            
            formData.forEach((value, key) => {{
                data[key] = value;
            }});
            
            try {{
                const response = await fetch('/survey/submit', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json'
                    }},
                    body: JSON.stringify(data)
                }});
                
                if (response.ok) {{
                    document.getElementById('formContent').style.display = 'none';
                    document.getElementById('successMessage').classList.add('show');
                }} else {{
                    alert('Failed to submit. Please try again.');
                }}
            }} catch (error) {{
                alert('Error submitting form. Please try again.');
            }}
        }});
    </script>
</body>
</html>
"""
        
        return html
        
    except Exception as e:
        return f"<h1>Error: {str(e)}</h1>"

@router.post("/submit")
async def submit_survey_response(request: Request):
    """Save survey response"""
    
    from app.core.database import get_db
    db = get_db()
    
    if db is None:
        raise HTTPException(500, "Database not available")
    
    try:
        data = await request.json()
        survey_id = data.get("survey_id")
        email = data.get("email")
        
        if not survey_id or not email:
            raise HTTPException(400, "Missing required fields")
        
        # Get survey template
        template = await db.survey_templates.find_one({"_id": ObjectId(survey_id)})
        
        if not template:
            raise HTTPException(404, "Survey not found")
        
        # Extract responses
        responses = {}
        questions = template.get("questions", [])
        
        for i in range(1, len(questions) + 1):
            key = f"question_{i}"
            if key in data:
                responses[questions[i-1].get('question', f'Question {i}')] = data[key]
        
        # Save response
        response_doc = {
            "survey_id": survey_id,
            "agent_id": template.get("agent_id"),
            "business_profile_id": template.get("user_id"),
            "email": email,
            "responses": responses,
            "submitted_at": datetime.utcnow()
        }
        
        await db.survey_responses.insert_one(response_doc)
        
        return {"success": True, "message": "Response saved successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to save response: {str(e)}")
