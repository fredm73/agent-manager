# modelConfig.py - Model discovery and configuration

from __future__ import annotations
from typing import Dict, List, Type
import requests

import os
from anthropic import Anthropic
from google import genai
from openai import OpenAI

from logic.appSettings import AppSettings
from logic.view import View
from logic.globals import Globals

#current pricing: https://models.litellm.ai/

class ModelConfig:
    """
    This class stores the models to use in the app.
    
    """
    model_names:dict[str, list[str]] = {}

    @classmethod
    #see if vendor has the model specified. If so, return name that pydantic Agent wants
    def check_name(cls, vendor:str, model:str) -> str:
        if ModelConfig.model_names == {}:
            ModelConfig.model_names = ModelConfig.vendor_model_names()
        if not vendor in ModelConfig.model_names.keys():
            raise RuntimeError(f'invalid vendor in ModelConfig.check_name')
        if not model in ModelConfig.model_names[vendor]:
            raise RuntimeError(f'invalid model name in ModelConfig.check_name')
        return f'{vendor}:{model}'
            
    @classmethod
    def capstone_model(cls) -> str:
        """
        return model id to be used in the Capstone agent. 
        """
        return ModelConfig.check_name(
            AppSettings.get_llm_provider(),
            AppSettings.get_llm_model(),
        )
        
    @classmethod
    def chat_model(cls) -> str:
        """
        return model id to be used in ongoing conversation. 
        """
        return ModelConfig.check_name(
            AppSettings.get_llm_provider(),
            AppSettings.get_llm_model(),
        )

    @classmethod
    def vendor_model_names(cls)->dict[str, list[str]]:
        #for 3 major vendors, return all their model names as given by the actual vendors
        results: dict[str, list[str]] = {}
        if os.getenv("OPENAI_API_KEY"):
            oai = OpenAI()
            models = oai.models.list()
            results["openai"] = sorted(m.id for m in oai.models.list())

        if os.getenv("ANTHROPIC_API_KEY"):
            ant = Anthropic()
            results["anthropic"] = sorted(m.id for m in ant.models.list())

        if os.getenv("GEMINI_API_KEY"):
            gem = genai.Client()
            names = sorted(
                name
                for model in gem.models.list()
                if (name := model.name) is not None
            )
            results["google"] = [s.removeprefix("models/") for s in names]

        return results
    
    @classmethod
    def get_config(cls) -> None:
        """
        Use open_router api to get current models/prices for 3 major suppliers
        Sets the model dict
        """
        def filter(provider:str, id:str)-> bool:
            #remove unwanted models
            okID =  id.lower()
            if not 'google' in provider:
                return True
            if 'gemini 2.' in okID: #gemini 2.x no longer good
                return False
            if 'gemma' in okID:
                return False
            if 'lyria' in okID:
                return False
            if 'image' in okID:
                return False
            if 'nano' in okID:
                return False
            if 'preview' in okID:
                return False
            return True
        
        def make_config(provider_name:str, model_id:str, model_name:str, 
                        prompt_cost:float, completion_cost:float) -> ModelConfig:
            #make ModelConfig from open router data
            id:str = model_id   #looks like 'Google/gemini-3.2-flash-lite'
            okId:str = id.rsplit("/", 1)[-1] #to the right of the '/' #id w/o the provider
            provider:str = provider_name.lower()
            if 'google' in provider:
                provider = 'google'
            elif 'openai' in provider:
                provider = 'openai'
            elif 'anthropic' in provider:
                provider = 'anthropic'
             #get model id with prefix that pydantic wants;
            okId = f'{provider}/{okId}'
            return ModelConfig(provider_name, okId, model_name, prompt_cost, completion_cost)

        url = "https://openrouter.ai/api/v1/models"
        response = requests.get(url).json()
        
        # Provider prefixes used in OpenRouter model IDs
        target_providers = [
            "google",
            "openai", 
            "anthropic"]
        
        ModelConfig.config_dict = {}
        official_model_names:dict[str, list[str]] = ModelConfig.vendor_model_names()

        for model in response.get("data", []):
            model_id = model.get("id", "")
            okID:str = model_id.lower()  #e.g. google/gemini-4-neon  'provider/' precedes id
            provider:str = ""
            for x in target_providers:
                if x in okID:
                    provider = x
                    break
            if provider == "":
                continue
            
            model_name:str = model.get("name")
            if not filter(provider, okID):
                continue
            
            pricing = model.get("pricing", {})
            if provider == 'google' and okID.removeprefix('google/') not in official_model_names['gemini']:
                continue
            elif provider == 'openai' and okID.removeprefix('openai/') not in official_model_names['openai']:
                continue
            elif provider == 'anthropic' and okID.removeprefix('anthropic/') not in official_model_names['anthropic']:
                continue
            
            # Convert per-token floats to per-1M-token floats
            prompt_cost = float(pricing.get("prompt", 0)) * 1_000_000
            prompt_cost = round(prompt_cost, 2)
            completion_cost = float(pricing.get("completion", 0)) * 1_000_000
            completion_cost = round(completion_cost,2)
            if prompt_cost > 2.50: #exclude if > $2.50/M
                continue
            if "batch" in model.get("name"):
                continue

            make_config(provider, model_id, model_name, prompt_cost, completion_cost)

            okConfig = ModelConfig(provider, model_id, 
                                model_name, prompt_cost, completion_cost)
            ModelConfig.config_dict[model_id] = okConfig
            
        return None

    def __init__(self, provider:str, id:str, name:str, prompt_cost:float,
                 completion_cost:float):
        self.provider = provider
        self.id = id
        self.name = name
        self.prompt_cost = prompt_cost # $/1M tokens
        self.completion_cost = completion_cost # $/1M tokens
