"""
LLM Service
Unified interface for multiple LLM providers: Claude, OpenAI, and Azure OpenAI
"""

import os
import asyncio
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider"""
    content: str
    model: str
    provider: str
    tokens_used: int
    cost: float
    metadata: Dict[str, Any] = None


class LLMService:
    """Unified interface for LLM providers"""
    
    def __init__(
        self,
        provider: str = "claude",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        azure_endpoint: Optional[str] = None,
        azure_deployment: Optional[str] = None,
        azure_api_version: str = "2024-02-15-preview",
        **kwargs
    ):
        """
        Initialize LLM service
        
        Args:
            provider: "claude", "openai", or "azure"
            model: Model name (e.g., "claude-sonnet-4-5-20250929", "gpt-4-turbo")
            api_key: API key for the provider
            azure_endpoint: Azure OpenAI endpoint URL (required for Azure)
            azure_deployment: Azure deployment name (required for Azure)
            azure_api_version: Azure API version
        """
        self.provider = provider.lower()
        self.model = model
        self.azure_endpoint = azure_endpoint
        self.azure_deployment = azure_deployment
        self.azure_api_version = azure_api_version
        
        # Initialize the appropriate client
        if self.provider == "claude":
            self._init_claude(api_key)
        elif self.provider == "openai":
            self._init_openai(api_key)
        elif self.provider == "azure":
            self._init_azure(api_key)
        else:
            raise ValueError(f"Unsupported provider: {provider}")
        
        # Cost tracking
        self.total_tokens = 0
        self.total_cost = 0.0
        
        logger.info(f"Initialized LLM service with provider: {self.provider}")
    
    def _init_claude(self, api_key: Optional[str]):
        """Initialize Anthropic Claude client"""
        try:
            import anthropic
            
            self.client = anthropic.Anthropic(
                api_key=api_key or os.getenv("ANTHROPIC_API_KEY")
            )
            
            if not self.model:
                self.model = "claude-sonnet-4-5-20250929"
                
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
    
    def _init_openai(self, api_key: Optional[str]):
        """Initialize OpenAI client"""
        try:
            import openai
            
            self.client = openai.OpenAI(
                api_key=api_key or os.getenv("OPENAI_API_KEY")
            )
            
            if not self.model:
                self.model = "gpt-4-turbo-preview"
                
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
    
    def _init_azure(self, api_key: Optional[str]):
        """Initialize Azure OpenAI client"""
        try:
            import openai
            
            endpoint = self.azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
            deployment = self.azure_deployment or os.getenv("AZURE_OPENAI_DEPLOYMENT")
            api_key = api_key or os.getenv("AZURE_OPENAI_API_KEY")
            
            if not endpoint:
                raise ValueError("Azure endpoint required. Set AZURE_OPENAI_ENDPOINT")
            if not deployment:
                raise ValueError("Azure deployment required. Set AZURE_OPENAI_DEPLOYMENT")
            
            self.client = openai.AzureOpenAI(
                api_key=api_key,
                api_version=self.azure_api_version,
                azure_endpoint=endpoint,
                azure_deployment=deployment
            )
            
            # For Azure, the model is the deployment name
            if not self.model:
                self.model = deployment
                
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.0,
        **kwargs
    ) -> LLMResponse:
        """
        Generate text using the configured LLM provider
        
        Args:
            prompt: User prompt/message
            system_prompt: System prompt (optional)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)
            **kwargs: Provider-specific parameters
        
        Returns:
            LLMResponse with generated text and metadata
        """
        if self.provider == "claude":
            return await self._generate_claude(prompt, system_prompt, max_tokens, temperature, **kwargs)
        elif self.provider == "openai":
            return await self._generate_openai(prompt, system_prompt, max_tokens, temperature, **kwargs)
        elif self.provider == "azure":
            return await self._generate_azure(prompt, system_prompt, max_tokens, temperature, **kwargs)
    
    async def _generate_claude(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> LLMResponse:
        """Generate with Claude"""
        try:
            messages = [{"role": "user", "content": prompt}]
            
            params = {
                "model": self.model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": messages,
            }
            
            if system_prompt:
                params["system"] = system_prompt
            
            response = self.client.messages.create(**params)
            
            content = response.content[0].text
            tokens = response.usage.input_tokens + response.usage.output_tokens
            
            # Claude pricing (as of 2024)
            cost = self._calculate_claude_cost(
                response.usage.input_tokens,
                response.usage.output_tokens,
                self.model
            )
            
            self.total_tokens += tokens
            self.total_cost += cost
            
            return LLMResponse(
                content=content,
                model=self.model,
                provider="claude",
                tokens_used=tokens,
                cost=cost,
                metadata={
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                }
            )
            
        except Exception as e:
            logger.error(f"Claude API error: {e}")
            raise
    
    async def _generate_openai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> LLMResponse:
        """Generate with OpenAI"""
        try:
            messages = []
            
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            content = response.choices[0].message.content
            tokens = response.usage.total_tokens
            
            # OpenAI pricing
            cost = self._calculate_openai_cost(
                response.usage.prompt_tokens,
                response.usage.completion_tokens,
                self.model
            )
            
            self.total_tokens += tokens
            self.total_cost += cost
            
            return LLMResponse(
                content=content,
                model=self.model,
                provider="openai",
                tokens_used=tokens,
                cost=cost,
                metadata={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                }
            )
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    async def _generate_azure(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> LLMResponse:
        """Generate with Azure OpenAI"""
        try:
            messages = []
            
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            
            messages.append({"role": "user", "content": prompt})
            
            response = self.client.chat.completions.create(
                model=self.azure_deployment,  # Azure uses deployment name
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            content = response.choices[0].message.content
            tokens = response.usage.total_tokens
            
            # Azure pricing (same as OpenAI for most models)
            cost = self._calculate_openai_cost(
                response.usage.prompt_tokens,
                response.usage.completion_tokens,
                self.model
            )
            
            self.total_tokens += tokens
            self.total_cost += cost
            
            return LLMResponse(
                content=content,
                model=self.azure_deployment,
                provider="azure",
                tokens_used=tokens,
                cost=cost,
                metadata={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "endpoint": self.azure_endpoint,
                    "deployment": self.azure_deployment,
                }
            )
            
        except Exception as e:
            logger.error(f"Azure OpenAI API error: {e}")
            raise
    
    def _calculate_claude_cost(self, input_tokens: int, output_tokens: int, model: str) -> float:
        """Calculate cost for Claude API call"""
        # Pricing as of 2024 (per million tokens)
        pricing = {
            "claude-sonnet-4-5-20250929": {"input": 3.00, "output": 15.00},
            "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
            "claude-3-opus-20240229": {"input": 15.00, "output": 75.00},
            "claude-3-sonnet-20240229": {"input": 3.00, "output": 15.00},
            "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
        }
        
        rates = pricing.get(model, {"input": 3.00, "output": 15.00})  # Default to Sonnet
        
        input_cost = (input_tokens / 1_000_000) * rates["input"]
        output_cost = (output_tokens / 1_000_000) * rates["output"]
        
        return input_cost + output_cost
    
    def _calculate_openai_cost(self, prompt_tokens: int, completion_tokens: int, model: str) -> float:
        """Calculate cost for OpenAI/Azure API call"""
        # Pricing as of 2024 (per million tokens)
        pricing = {
            "gpt-4-turbo-preview": {"input": 10.00, "output": 30.00},
            "gpt-4-turbo": {"input": 10.00, "output": 30.00},
            "gpt-4": {"input": 30.00, "output": 60.00},
            "gpt-4-32k": {"input": 60.00, "output": 120.00},
            "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
            "gpt-3.5-turbo-16k": {"input": 3.00, "output": 4.00},
        }
        
        rates = pricing.get(model, {"input": 10.00, "output": 30.00})  # Default to GPT-4 Turbo
        
        input_cost = (prompt_tokens / 1_000_000) * rates["input"]
        output_cost = (completion_tokens / 1_000_000) * rates["output"]
        
        return input_cost + output_cost
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get cumulative usage statistics"""
        return {
            "provider": self.provider,
            "model": self.model,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
        }
    
    async def batch_generate(
        self,
        prompts: List[str],
        system_prompt: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.0,
        **kwargs
    ) -> List[LLMResponse]:
        """
        Generate responses for multiple prompts in parallel
        
        Args:
            prompts: List of prompts to process
            system_prompt: System prompt (same for all)
            max_tokens: Maximum tokens per response
            temperature: Sampling temperature
        
        Returns:
            List of LLMResponse objects
        """
        tasks = [
            self.generate(prompt, system_prompt, max_tokens, temperature, **kwargs)
            for prompt in prompts
        ]
        
        return await asyncio.gather(*tasks)


def create_llm_service(config: Optional[Dict[str, Any]] = None) -> LLMService:
    """
    Factory function to create LLM service from configuration
    
    Args:
        config: Configuration dictionary with LLM settings
    
    Returns:
        Configured LLMService instance
    """
    if config is None:
        config = {}
    
    # Get provider from config or environment
    provider = config.get("llm", {}).get("primary_provider", os.getenv("LLM_PROVIDER", "claude"))
    
    # Get model based on provider
    models = config.get("llm", {}).get("model", {})
    model = models.get(provider)
    
    # Get API keys
    api_keys = config.get("llm", {}).get("api_keys", {})
    
    if provider == "claude":
        return LLMService(
            provider="claude",
            model=model,
            api_key=api_keys.get("claude") or os.getenv("ANTHROPIC_API_KEY")
        )
    
    elif provider == "openai":
        return LLMService(
            provider="openai",
            model=model,
            api_key=api_keys.get("openai") or os.getenv("OPENAI_API_KEY")
        )
    
    elif provider == "azure":
        azure_config = config.get("llm", {}).get("azure", {})
        return LLMService(
            provider="azure",
            model=model,
            api_key=api_keys.get("azure") or os.getenv("AZURE_OPENAI_API_KEY"),
            azure_endpoint=azure_config.get("endpoint") or os.getenv("AZURE_OPENAI_ENDPOINT"),
            azure_deployment=azure_config.get("deployment") or os.getenv("AZURE_OPENAI_DEPLOYMENT"),
            azure_api_version=azure_config.get("api_version", "2024-02-15-preview")
        )
    
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")

