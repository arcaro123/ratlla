"""Bounded LRU surface cache. A single oversize image is returned without evicting every entry."""
from collections import OrderedDict

class SurfaceCache(OrderedDict):
    def __init__(self,limit=120,budget=32*1024*1024):
        super().__init__();self.limit=limit;self.budget=budget;self.bytes=0;self.weights={}
    @staticmethod
    def weight(value):
        if hasattr(value,"get_pitch") and hasattr(value,"get_height"):
            return value.get_pitch()*value.get_height()
        return 64
    def __getitem__(self,key):
        value=super().__getitem__(key);self.move_to_end(key);return value
    def get(self,key,default=None):
        return self[key] if key in self else default
    def __setitem__(self,key,value):
        if key in self:self.__delitem__(key)
        size=self.weight(value)
        # Keep the latest value even if oversized: callers commonly write then read.
        while self and (len(self)>=self.limit or self.bytes+size>self.budget):
            self.popitem(last=False)
        super().__setitem__(key,value);self.weights[key]=size;self.bytes+=size
    def __delitem__(self,key):
        super().__delitem__(key);self.bytes-=self.weights.pop(key,0)
    def popitem(self,last=True):
        key=next(reversed(self)) if last else next(iter(self))
        value=super().__getitem__(key);self.__delitem__(key);return key,value
    def pop(self,key,*default):
        if key not in self:
            if default:return default[0]
            raise KeyError(key)
        value=super().__getitem__(key);self.__delitem__(key);return value
    def clear(self):
        super().clear();self.weights.clear();self.bytes=0
