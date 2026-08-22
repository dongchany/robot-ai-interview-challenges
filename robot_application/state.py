from dataclasses import dataclass
from typing import Optional

# 单个人的状态
@dataclass
class PersonState:
    present: bool = False                
    greeted: bool = False                
    departed_at: Optional[float] = None 
    departure_suppressed: bool = False   
    