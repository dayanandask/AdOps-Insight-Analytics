from database import SessionLocal
import models
from auth import hash_password

def seed():
    db = SessionLocal()
    try:
        # Add roles
        roles = ["Admin", "Manager", "Executive"]
        for role_name in roles:
            if not db.query(models.Role).filter(models.Role.name == role_name).first():
                db.add(models.Role(name=role_name))
        db.commit()

        # Add admin user
        admin_role = db.query(models.Role).filter(models.Role.name == "Admin").first()
        if not db.query(models.User).filter(models.User.email == "admin@example.com").first():
            new_user = models.User(
                username="admin",
                email="admin@example.com",
                password=hash_password("adminpassword"),
                role_id=admin_role.id
            )
            db.add(new_user)
            db.commit()
            print("Seeding successful! Admin user: admin@example.com / adminpassword")
        else:
            print("Admin user already exists.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
