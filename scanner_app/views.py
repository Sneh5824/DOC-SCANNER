# scanner_app/views.py

from django.shortcuts import render
from django.core.files.storage import FileSystemStorage
from .scanner import process_image, DocumentNotFoundError
import os

def index_view(request):
    processed_image_url = None
    error_message = None

    if request.method == 'POST' and request.FILES.get('document'):
        print("--- DEBUG: POST request received. ---") # DEBUG PRINT
        uploaded_file = request.FILES['document']
        fs = FileSystemStorage()
        filename = fs.save(uploaded_file.name, uploaded_file)
        uploaded_file_path = fs.path(filename)
        print(f"--- DEBUG: Original file saved to: {uploaded_file_path} ---") # DEBUG PRINT
        
        try:
            print("--- DEBUG: Calling process_image... ---") # DEBUG PRINT
            temp_path, final_filename = process_image(uploaded_file_path)
            print(f"--- DEBUG: process_image successful. Temp file at: {temp_path} ---") # DEBUG PRINT
            
            with open(temp_path, 'rb') as f:
                fs.save(final_filename, f)
            print(f"--- DEBUG: Final file '{final_filename}' saved to media folder. ---") # DEBUG PRINT
            
            processed_image_url = fs.url(final_filename)
            os.remove(temp_path)

        except DocumentNotFoundError as e:
            error_message = "Could not find a document in the image. Please try again with a clearer picture."
            print(f"--- DEBUG: DocumentNotFoundError caught: {e} ---") # DEBUG PRINT
        except Exception as e:
            error_message = f"An unexpected error occurred. Please check server logs."
            print(f"--- DEBUG: A general exception was caught: {e} ---") # DEBUG PRINT
        finally:
            if fs.exists(filename):
                os.remove(fs.path(filename))
                print(f"--- DEBUG: Cleaned up original file: {uploaded_file_path} ---") # DEBUG PRINT

    return render(request, 'scanner_app/index.html', {
        'processed_image_url': processed_image_url,
        'error_message': error_message,
    })