# app/firebase.py

from fastapi import HTTPException

import firebase_admin
from firebase_admin import credentials , auth

cred = credentials.Certificate("serviceFirestore.json")

if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)


def verify_firebase_token(firebaseToken: str):
    try:
        decoded_token = auth.verify_id_token(firebaseToken)

        return {
            "uid": decoded_token["uid"],
            "email": decoded_token.get("email"),
            "name": decoded_token.get("name"),
            "email_verified": decoded_token.get("email_verified", False),
        }

    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid Firebase token")