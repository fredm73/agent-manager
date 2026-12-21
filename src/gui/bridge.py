"""
bridge.py - Utilities for bridging async and Tkinter calls in a single-threaded asyncio+Tk app.
Assumes Tkinter mainloop and asyncio event loop are on the same (main) thread. See projectMain.py for how both loops get serviced.
Any function on the main thread that is long runnning (because CPU bound or long file/web access) will stall the GUI. This is true 
even if the function is async and on the async loop.

So, any function that is long running should use asyncio.to_thread. The python interpreter checks (about every 5ms) if the OS has switched
threads, and if so releases the GIL to the other thread. This means only one thread can run at a time, but when designers drop into C they
can release the GIL.

This app uses the pydantic-ai framework and I believe that any Tool defined with def async will be awaited by the framework.
When these tools might take a long time (I/O or CPU), I put that in an internal function and did asyncio.to_thread and awaited the result.

Any non-tool funtion in the app is ultimately called by the GUI and hence will stall the GUI if it takes a long time.
We handle that problem like the Tool solution: have an internal function and use tk_to_asyn on. That will put it on another
thread, and if it has I/O, etc, it will not stall the GUI when it is doing that.

However, the call to tk_to_async does not return to the CALLER. The function wrapped by the tk_to_async must figure out what to do 
with the results. It can call the tkinter function to display the results.

Note: The only reason to make a function async def is because it has an 'await' in it, as do all the upstream functions that called it.
Given that, I don't see why any function in the app would be marked 'async def' unless it is called by a Tool or is being put on the
async thread via tk_to_async.


"""

import asyncio 

def tk_to_async(async_func, *args, **kwargs)->asyncio.Task:
    """
    Schedule an async function from Tkinter context using asyncio.create_task.
    Usage: tk_to_async(async_func, arg1, arg2)

    Assumes a single-threaded event loop (Tk runs on asyncio loop).
    
    tkinter functions (and callers of tkinter functions) cannot be marked async and so cannot be awaited by the GUI thread.
    Hence we do not want tkinter functions to call long running functions.
    
    The CALLER of tk_to_async wants to run async_func, but CANNOT wait for it (possibly because it is, or was called by,
    the GUI). 
    Hence it is up to 'async_func' to dispose of its results, perhaps by updating the GUI or calling a callback of some sort.

    """
    #schedule the async function to run on the event loop
    task: asyncio.Task = asyncio.create_task(async_func(*args, **kwargs)) 
    return task




