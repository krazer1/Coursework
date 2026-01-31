from pydantic import BaseModel, ConfigDict


class CategoryBase(BaseModel):
    name: str
    tittle: str


class CategoryCreate(CategoryBase):
    pass


class CategoryOut(CategoryBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
