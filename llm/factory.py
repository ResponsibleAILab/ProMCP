"""LLM Factory Module.

This module handles model configuration and factory creation for different LLM 
providers, supporting multiple model types and deployment configurations.

Classes:
    ModelConfig: Configuration container for specific models
    LLMFactory: Factory for creating LLM provider instances
"""

import os
from typing import Dict, Any
from openai import AsyncOpenAI, AsyncAzureOpenAI
from .provider import LLMProvider
import config.config_loader as config_loader


class ModelConfig:
    """Configuration container for a specific model.
    
    Stores model-specific configuration including provider type,
    API credentials, and deployment details.
    
    Attributes:
        name: Model name identifier
        provider_type: Type of provider ('azure', 'openai', etc.)
        config: Dictionary of additional configuration parameters
        
    Example:
        >>> config = ModelConfig("gpt-4o", "azure", api_key="...", endpoint="...")
    """
    
    def __init__(self, name: str, provider_type: str, **kwargs: Any) -> None:
        """Initialize model configuration.
        
        Args:
            name: Model name identifier
            provider_type: Type of provider ('azure', 'openai', etc.)
            **kwargs: Additional configuration parameters
        """
        self.name: str = name
        self.provider_type: str = provider_type
        self.config: Dict[str, Any] = kwargs


class LLMFactory:
    """Factory for creating LLM providers for different models.
    
    This class manages model configurations and creates appropriate
    LLM provider instances based on the model type and configuration.
    
    Example:
        >>> configs = LLMFactory.get_model_configs()
        >>> provider = await LLMFactory.create_llm_provider(configs["gpt-4o"])
    """
    
    @staticmethod
    def get_model_configs() -> Dict[str, ModelConfig]:
        """Get all available model configurations from environment variables.
        
        Scans environment variables to detect available API keys and endpoints,
        then creates ModelConfig instances for each available model.
        
        Returns:
            Dictionary mapping model names to ModelConfig instances
        """
        configs = {}
        
        # Azure OpenAI models
        if os.getenv("AZURE_OPENAI_API_KEY") and os.getenv("AZURE_OPENAI_ENDPOINT"):
            configs["o4-mini"] = ModelConfig(
                name="o4-mini",
                provider_type="azure",
                api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                deployment_name="o4-mini"
            )
            
            configs["gpt-4o"] = ModelConfig(
                name="gpt-4o",
                provider_type="azure",
                api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                deployment_name="gpt-4o"
            )
            
            configs["gpt-4o-mini"] = ModelConfig(
                name="gpt-4o-mini",
                provider_type="azure",
                api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                deployment_name="gpt-4o-mini"
            )
            
            configs["o3"] = ModelConfig(
                name="o3",
                provider_type="azure",
                api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                deployment_name="o3"
            )
        
            configs["gpt-5"] = ModelConfig(
                name="gpt-5",
                provider_type="azure",
                api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                deployment_name="gpt-5"
            )
         # OpenRouter models
        if os.getenv("OPENROUTER_API_KEY"):
            configs["mistral-small-3.2-24b-instruct"] = ModelConfig(
                name="mistral-small-3.2-24b-instruct",
                provider_type="openrouter",
                api_key=os.getenv("OPENROUTER_API_KEY"),
                base_url="https://openrouter.ai/api/v1",
                model_name="mistralai/mistral-small-3.2-24b-instruct"
            )
        
        # Llama models
        llama_models = [
            ("llama-4-maverick", "LLAMA_4_MAVERICK"),
            ("llama-3-2-90b", "LLAMA_3_2_90B"),
            ("llama-3-3-70b", "LLAMA_3_3_70B"),
            ("llama-3-1-70b-instruct", "LLAMA_3_1_70B_INSTRUCT"),
            ("llama-3-1-70b-dev", "LLAMA_3_1_70B_DEV"),
            ("llama-3-1-8b", "LLAMA_3_1_8B")
        ]
        
        for model_name, env_prefix in llama_models:
            api_key = os.getenv(f"{env_prefix}_API_KEY")
            if api_key:
                configs[model_name] = ModelConfig(
                    name=model_name,
                    provider_type="openai_compatible",
                    api_key=api_key,
                    base_url=os.getenv(f"{env_prefix}_BASE_URL"),
                    model_name=os.getenv(f"{env_prefix}_MODEL")
                )
                # -----------------------------
                # Ollama (local) models
                # -----------------------------
                # Configure via:
                #   OLLAMA_BASE_URL (default: http://localhost:11434/v1)
                #   OLLAMA_MODELS   (comma-separated list, e.g. "llama3.1:8b,qwen2.5:7b")
                ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
                ollama_models = os.getenv("OLLAMA_MODELS", "")
                if ollama_models:
                    for m in [s.strip() for s in ollama_models.split(",") if s.strip()]:
                        # Ollama's OpenAI-compatible API does not require a real key,
                        # but the OpenAI client expects a string. Use a harmless token.
                        configs[m] = ModelConfig(
                            name=m,
                            provider_type="ollama",
                            api_key=os.getenv("OLLAMA_API_KEY", "ollama"),
                            base_url=ollama_base,
                            model_name=m
                        )
        # -----------------------------
        # Ollama (local) models fallback
        # -----------------------------
        # If no cloud models are configured, fall back to local Ollama.
        # Configure via environment variables:
        #   OLLAMA_BASE_URL (optional, default: http://localhost:11434/v1)
        #   OLLAMA_MODELS   (comma-separated list, "llama3.2:3b, mistral-small3.2, gemma3:4b,llama3:latest")
        if not configs:
            ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
            ollama_models = os.getenv("OLLAMA_MODELS", "").strip()

            # If user didn't set OLLAMA_MODELS, default to a common name
            if not ollama_models:
                ollama_models = "llama3:latest"

            for m in [s.strip() for s in ollama_models.split(",") if s.strip()]:
                # Ollama doesn't really need an API key, but the OpenAI client
                # expects a string, so we just pass a dummy token.
                configs[m] = ModelConfig(
                    name=m,
                    provider_type="ollama",
                    api_key=os.getenv("OLLAMA_API_KEY", "ollama"),
                    base_url=ollama_base,
                    model_name=m,
                )
        return configs
    
    @staticmethod
    async def create_llm_provider(model_config: ModelConfig) -> LLMProvider:
        """Create an LLM provider for the given model configuration.
        
        Creates appropriate client and provider instance based on the
        model configuration's provider type.
        
        Args:
            model_config: Configuration for the model to create
            
        Returns:
            Configured LLMProvider instance
            
        Raises:
            ValueError: If provider type is not supported
        """
        
        if model_config.provider_type == "azure":
            client = AsyncAzureOpenAI(
                azure_endpoint=model_config.config["endpoint"],
                api_key=model_config.config["api_key"],
                api_version=config_loader.get_azure_api_version()
            )
            return LLMProvider(
                client=client,
                deployment_name=model_config.config["deployment_name"],
                provider_type="azure"
            )
            
        elif model_config.provider_type == "openai_compatible":
            client = AsyncOpenAI(
                api_key=model_config.config["api_key"],
                base_url=model_config.config["base_url"]
            )
            return LLMProvider(
                client=client,
                deployment_name=model_config.config["model_name"],
                provider_type="openai_compatible"
            )
        elif model_config.provider_type == "openrouter":
            client = AsyncOpenAI(
                api_key=model_config.config["api_key"],
                base_url=model_config.config["base_url"]
            )
            return LLMProvider(
                client=client,
                deployment_name=model_config.config["model_name"],
                provider_type="openrouter"
            )
        elif model_config.provider_type == "ollama":
            # Use the same OpenAI client pointed at Ollama's OpenAI-compatible endpoint
            client = AsyncOpenAI(
                api_key=model_config.config.get("api_key", "ollama"),
                base_url=model_config.config["base_url"]
            )
            return LLMProvider(
                client=client,
                deployment_name=model_config.config["model_name"],
                provider_type="ollama"
            )
        
        else:
            raise ValueError(f"Unsupported provider type: {model_config.provider_type}")