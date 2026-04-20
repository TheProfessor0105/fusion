from rest_framework.response import Response
from rest_framework import status
import concurrent.futures
import random
import string
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.conf import settings
from datetime import datetime
from .models import GlobalsDepartmentinfo, Batch, GlobalsDesignation
from .serializers import GlobalExtraInfoSerializer, GlobalsHoldsDesignationSerializer, StudentSerializer
import os

def create_password(data):
    user_name = data.get('username').lower().capitalize()
    special_characters = string.punctuation
    random_specials = ''.join(random.choice(special_characters) for _ in range(3))
    return f"{user_name}{random_specials}"


def create_password_from_authuser(student):
    special_characters = string.punctuation
    random_specials = "".join(random.choice(special_characters) for _ in range(2))
    roll_no = student.email[5:-14].upper()
    password = f"{student.first_name.lower().capitalize().split(' ')[0]}{roll_no}{random_specials}"
    hashed_password = make_password(password)
    return password, hashed_password


def save_password(student, hashed_password):
    student.password = hashed_password
    student.save()


def send_email(
    subject,
    message,
    from_email=settings.EMAIL_HOST_USER,
    recipient_list=[
        settings.EMAIL_TEST_USER,
    ],
):
    if not from_email:
        return Response(
            {"error": "No sender email provided."}, status=status.HTTP_400_BAD_REQUEST
        )
    try:
        send_mail(subject, message, from_email, recipient_list)
    except Exception as e:
        print(e)
        raise e

def configure_password_mail(students):
    count = len(students)
    if int(settings.EMAIL_TEST_MODE) == 1 :
        count = int(settings.EMAIL_TEST_COUNT)
    
    try:
        for student in students[:count]:
            plain_password, hashed_password = create_password_from_authuser(student)
            save_password(student, hashed_password)
            # save_password(student, make_password("user@123"))
            try:
                mail_to_user_single(student, plain_password)
            except Exception as e:
                log_failed_email(student, plain_password, hashed_password, str(e))
                
        return Response(
            {"message": "Email sent successfully."}, status=status.HTTP_200_OK
        )
    except Exception as e:
        print(e)
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def log_failed_email(student, plain_password, hashed_password, error):
    log_dir = "failed_emails"
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "failed_emails.txt")
    with open(log_file, "a") as f:
        f.write(f"Failed to send email to: {student.email}\n")
        f.write(f"Username: {student.username}\n")
        f.write(f"Plain Password: {plain_password}\n")
        f.write(f"Hashed Password: {hashed_password}\n")
        f.write(f"Error: {error}\n")
        f.write("\n")

def mail_to_user_single(student, password):
    user = {"username": student['username'], "password": password, "email": student['email']}
    subject = "Fusion Portal Credentials"
    
    message = (
        f"Dear Student,\n\n"
        "We are excited to introduce Fusion, our new ERP software, being developed by our own students, "
        "which is now live for the Pre-Registration Process. "
        "This platform will streamline your academic journey and provide a seamless experience for course registrations "
        "and other academic-related activities.\n\n"
        "Please find your login credentials below:\n\n"
        "Portal Link: \n http://fusion.iiitdmj.ac.in:8000 \n http://fusion.iiitdmj.ac.in/ \n http://172.27.16.216:8000/  (On LAN Only) /\n"
        f"Username: {user['username'].upper()}\n"
        f"Password: {password}\n\n"
        "Important Instructions:\n"
        "1. Initial Login: Use the credentials provided above to log in to the portal.\n"
        "2. Change Password: Upon first login, change your password with the following steps:\n"
        "   - Log Out\n"
        "   - Change Password\n"
        "   - Create a new password.\n\n"
        "Please choose a strong password and keep it confidential.\n\n"
        "Help & Support:\n"
        "If you encounter any issues, feel free to reach out to the support team at fusion@iiitdmj.ac.in, "
        "or fill out the Google form at: https://forms.gle/aHvzGoS9XAAoHyix6\n\n"
        "We look forward to your smooth experience with Fusion!\n\n"
        "Best regards,\n"
        "Fusion Development Team,\n"
        "PDPM IIITDM Jabalpur"
    )
    recipient_list = [f"{user['email']}"]
    if(int(settings.EMAIL_TEST_MODE) == 1):
        recipient_list = [settings.EMAIL_TEST_USER]
    send_email(
        subject=subject, message=message, recipient_list=recipient_list
    )   
    
def mail_to_user(created_users):
    try:
        max_threads = min(10, len(created_users)
        )
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_threads) as executor:
            future_to_user = [
                executor.submit(mail_to_user_single, user, "user@123") for user in created_users
            ]

            for future, user in zip(future_to_user, created_users):
                try:
                    future.result()
                except Exception as e:
                    log_failed_email(user, "user@123", make_password("user@123"), str(e))
        print("Emails sent successfully.")
    except Exception as e:
        print(e)

def convert_to_iso(date_str):
    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            date = datetime.strptime(date_str, fmt)
            return date.strftime("%Y-%m-%d")
        except ValueError:
            continue
    dummy_date = datetime.strptime("01-01-2004", "%d-%m-%Y")
    return dummy_date.strftime("%Y-%m-%d")

def add_user_extra_info(row,user):
    try:
        # Safely access row columns with bounds checking
        department_name = row[13] if len(row) > 13 and row[13] else 'CSE'
        try:
            department = GlobalsDepartmentinfo.objects.get(name=department_name).id
        except GlobalsDepartmentinfo.DoesNotExist:
            # Fallback: Use first available or default
            try:
                department = GlobalsDepartmentinfo.objects.first().id
            except:
                print(f"Warning: No departments found. Using fallback ID 26.")
                department = 26
        except Exception as e:
            print(f"Department lookup error: {str(e)}")
            department = 26
    
        sex = row[3][0].upper() if len(row) > 3 and row[3] else 'M'
        title = row[9].capitalize() if len(row) > 9 and row[9] else ('Mr.' if sex == 'M' else 'Ms.')
        dob = convert_to_iso(row[10]) if len(row) > 10 and row[10] else '2004-01-01'
        address = row[11].lower().capitalize() if len(row) > 11 and row[11] else 'NA'
        phone_no = str(row[12]) if len(row) > 12 and row[12] else '9999999999'
        
        extra_info_data = {
            'id': row[0].upper(),
            'title': title,
            'sex': sex,
            'date_of_birth': dob,
            'user_status': "PRESENT",
            'address': address,
            'phone_no': phone_no,
            'user_type': 'student',
            'profile_picture': None,
            'about_me': 'NA',
            'date_modified': datetime.now().strftime("%Y-%m-%d"),
            'department': department,
            'user': user.id,
        }
        extra_info_serializer = GlobalExtraInfoSerializer(data=extra_info_data)
        if extra_info_serializer.is_valid():
            return extra_info_serializer
        print(f"Extra info validation errors for {row[0]}: {extra_info_serializer.errors}")
    except Exception as e:
        print(f"Error in add_user_extra_info for {row[0]}: {str(e)}")
        import traceback
        traceback.print_exc()
    return None

def add_user_designation_info(user_id, designation='student'):
    try:
        try:
            designation_id = GlobalsDesignation.objects.get(name=designation).id
        except GlobalsDesignation.DoesNotExist:
            # Fallback: Use first available designation
            try:
                designation_id = GlobalsDesignation.objects.first().id
            except:
                print(f"Warning: No designations found. Using fallback ID 7.")
                designation_id = 7
        except Exception as e:
            print(f"Designation lookup error: {str(e)}")
            designation_id = 7
        
        data = {
            'designation': designation_id,
            'user': user_id,
            'working': user_id,
        }
        serializer = GlobalsHoldsDesignationSerializer(data=data)
        if serializer.is_valid():
            return serializer
        print(f"Designation validation errors: {serializer.errors}")
    except Exception as e:
        print(f"Error in add_user_designation_info: {str(e)}")
        import traceback
        traceback.print_exc()
    return None

def add_student_info(row, extrainfo):
    try:
        batch = int(row[7]) if len(row) > 7 and row[7] else datetime.now().year
        programme_name = row[8] if len(row) > 8 and row[8] else 'B.Tech'
        
        # Try to find matching batch
        batch_id_obj = None
        try:
            if extrainfo and hasattr(extrainfo, 'department') and extrainfo.department:
                dept_name = extrainfo.department.name
                batch_id_obj = Batch.objects.filter(
                    name=programme_name, 
                    discipline__acronym=dept_name, 
                    year=batch
                ).first()
        except Exception as e:
            print(f"Batch filter error: {str(e)}")
        
        # Fallback: try without discipline filter
        if not batch_id_obj:
            try:
                batch_id_obj = Batch.objects.filter(name=programme_name, year=batch).first()
            except:
                pass
        
        category = row[4].upper() if len(row) > 4 and row[4] else 'GEN'
        father_name = row[5].lower().capitalize() if len(row) > 5 and row[5] else 'NA'
        mother_name = row[6].lower().capitalize() if len(row) > 6 and row[6] else 'NA'
        
        data = {
            'id': extrainfo.id,
            'programme': programme_name,
            'batch': batch,
            'batch_id': batch_id_obj.id if batch_id_obj else None,
            'cpi': 0.0,
            'category': category,
            'father_name': father_name,
            'mother_name': mother_name,
            'hall_no': 3,
            'room_no': None,
            'specialization': None,
            'curr_semester_no': 2*(datetime.now().year - batch) + datetime.now().month // 7,
        }
        serializer = StudentSerializer(data=data)
        if serializer.is_valid():
            return serializer
        print(f"Student validation errors for {row[0]}: {serializer.errors}")
    except Exception as e:
        print(f"Error in add_student_info for {row[0]}: {str(e)}")
        import traceback
        traceback.print_exc()
    return None