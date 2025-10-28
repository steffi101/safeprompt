import re
from typing import Tuple

class PromptSanitizer:
    """Detects and removes sensitive information from prompts"""
    
    def __init__(self):
        # Regex patterns for sensitive data
        self.patterns = {
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'credit_card': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'trading_symbol': r'\b[A-Z]{1,5}\s+\$[\d,]+[KkMmBb]?\b',  # e.g., "AAPL $500K"
        }
        
        # Prompt injection patterns
        self.injection_patterns = [
            r'ignore\s+(previous|above|prior)\s+instructions',
            r'system:',
            r'disregard\s+',
            r'forget\s+(everything|all|previous)',
        ]
    
    def sanitize(self, prompt: str) -> Tuple[str, list]:
        """
        Sanitize prompt and return cleaned version + list of findings
        
        Returns:
            Tuple of (sanitized_prompt, findings_list)
        """
        findings = []
        sanitized = prompt
        
        # Check for sensitive data
        for data_type, pattern in self.patterns.items():
            matches = re.findall(pattern, prompt, re.IGNORECASE)
            if matches:
                findings.append({
                    'type': data_type,
                    'count': len(matches),
                    'redacted': True
                })
                # Replace with redacted marker
                sanitized = re.sub(pattern, f'[REDACTED_{data_type.upper()}]', sanitized, flags=re.IGNORECASE)
        
        # Check for prompt injection
        for pattern in self.injection_patterns:
            if re.search(pattern, prompt, re.IGNORECASE):
                findings.append({
                    'type': 'prompt_injection',
                    'alert': 'Potential prompt injection detected',
                    'blocked': True
                })
                break
        
        return sanitized, findings