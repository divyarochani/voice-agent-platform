from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime

class Address(BaseModel):
    street:  str = ""
    city:    str = ""
    state:   str = ""
    pincode: str = ""
    country: str = "India"

class Social(BaseModel):
    instagram: str = ""
    facebook:  str = ""
    linkedin:  str = ""

class BusinessProfileCreate(BaseModel):
    owner_name:       str = ""
    owner_phone:      str = ""
    owner_email:      str = ""
    designation:      str = ""
    business_name:    str = ""
    business_type:    str = ""
    tagline:          str = ""
    description:      str = ""
    address:          Address = Address()
    logo_url:         str = ""
    images:           List[str] = []
    website:          str = ""
    gstin:            str = ""
    established_year: Optional[int] = None
    employee_count:   str = ""
    social:           Social = Social()

class BusinessProfileOut(BusinessProfileCreate):
    id:         str
    user_id:    str
    verified:   bool
    created_at: datetime
