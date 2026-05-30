from fastapi import FastAPI, Path, HTTPException, Query
import json 
from fastapi.responses import JSONResponse 
from pydantic import BaseModel, computed_field, Field
from typing import Annotated, Literal, Optional

app = FastAPI()

# helper function to load/read data
def load_data():
    with open('patients.json', 'r') as f:
        data = json.load(f) 
    return data

# utility function to save data
def save_data(data):
    with open('patients.json', 'w') as f:
        json.dump(data, f)


@app.get("/")
def hello():
    return {'message': 'Patient Management System API'}

@app.get('/about')
def about():
    return {'message': 'A fully functional API to manage your patient records'}

@app.get('/view')
def view():
    # fetching data using load_data function
    data = load_data()
    return data

# without custom exception or status code
# @app.get('/patient/{patient_id}')
# def view_patient(patient_id: str):
#     data = load_data()
#     if patient_id in data:
#         return data[patient_id]
#     return {'error': 'patient not found'}

# with http exception
@app.get('/patient/{patient_id}')
def view_patient(patient_id: str = Path(..., description='ID of the patient in the DB', example='P001')):
    data = load_data()
    if patient_id in data:
        return data[patient_id]
    raise HTTPException(status_code=404, detail='Patient not found')


# order is optional and it's default value is asc
# check here: http://127.0.0.1:8000/sort?sort_by=height
@app.get('/sort')
def sort_patients(sort_by: str = Query(..., description="Sort on the basis of height, weight, or BMI"), order: str = Query('asc', description='sort in asc or desc order')):

    valid_fields = ['height', 'weight', 'bmi']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Invalid field, select from {valid_fields}')
    
    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail="Invalid order, select between asc and desc")
    
    data = load_data()

    sort_order = True if order=='desc' else False
    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by, 0), reverse=sort_order)

    return sorted_data


# POST method

class Patient(BaseModel):
    id: Annotated[str, Field(..., description='ID of the patient', examples=['P001'])]
    name: Annotated[str, Field(..., description='Full name of the patient')]
    city: Annotated[str, Field(..., description='City where the patient currently lives')]
    age: Annotated[int, Field(..., gt=0, lt=120, description='Age of the patient')]
    gender: Annotated[Literal['male', 'female', 'other'], Field(...,description='Gender of the patient')]
    height: Annotated[float, Field(..., gt=0,description='Height of the patient in meters')]
    weight: Annotated[float, Field(..., gt=0,description='Weight of the patient in kg')]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight/(self.height**2), 2)
        return bmi
    
    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi < 25:
            return 'Normal'
        elif self.bmi < 30:
            return 'Normal'
        else:
            return 'Overweight'

@app.post('/create')
def create_patient(patient: Patient):
    # load existing data
    data = load_data()

    # check if the patient already exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exists')
    
    #convert pydantic object to a dictionary (format: key = value)
    data[patient.id] = patient.model_dump(exclude=['id'])

    # new patient added to the database
    save_data(data)

    return JSONResponse(status_code=201, content={'message': 'patient created successfully'})


# Update 
class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    gender: Annotated[Optional[Literal['male', 'female', 'other']], Field(default=None)]
    height: Annotated[Optional[float], Field(gt=0, default=None)]
    weight: Annotated[Optional[float], Field(gt=0, default=None)]

@app.put('/edit/{patient_id}')
def updatePatient(patient_id: str, patient_update:PatientUpdate):

    # load data
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    
    # if the patient exists, fetching their detail
    existing_patient_info = data[patient_id]

    # convert pydantic object to dictionary, while also excluding the ones that are not entered by client
    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    # loop on updated_patient_info to extract both key and value, and update the values of existing info
    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value

    # since bmi and verdict are computed automatically so we'll have to create a pydantic object of this new updated dictionary so its bmi and verdict can get computed | then convert the object back to dictionary 
    # PatientUpdate doesn't have id
    existing_patient_info['id'] = patient_id
    patient_pydantic_object = Patient(**existing_patient_info)
    existing_patient_info = patient_pydantic_object.model_dump(exclude=['id'])

    # updating the value of the patient id
    data[patient_id] = existing_patient_info

    # saving the data
    save_data(data)

    return JSONResponse(status_code=200, content={'message': 'patient updated'})

# Delete
@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):
    # load data
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient does not exist")
    
    del data[patient_id]
    
    save_data(data)

    return JSONResponse(status_code=200, content={'message': 'patient deleted'})