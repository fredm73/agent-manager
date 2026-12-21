#tester.py
from gui.bridge import tk_to_async

from logic.view import View
from logic.tools import Tools
from logic.modelConfig import ModelConfig

class Tester:
    output:str = "test failed"

    @classmethod
    def modelNames(cls):
        output = ModelConfig.vendor_model_names()
        print(output)

    @classmethod
    def toolDescrip(cls):
        output = Tools.tool_strings
        print(output)

    @classmethod
    def getTools(cls):
        output = Tools.get_tools()
        print(output)

    @classmethod
    def getModels(cls):
        foo = ModelConfig.get_config()
        print(foo)

    @classmethod
    def makeAndRunAgent(cls):
        prompt = View.get_prompt()
        tk_to_async(View.submit_prompt_and_await_reply, prompt)
    