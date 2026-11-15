import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

_output_folder_name = None

def get_output_folder_name():
    global _output_folder_name
    if _output_folder_name is None:
        _output_folder_name = f"kttools_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    return _output_folder_name

def create_target_folder(top_folder_directory):
    target_directory = os.path.join(os.path.dirname(top_folder_directory), get_output_folder_name())
    if not os.path.exists(target_directory):
        os.makedirs(target_directory)
    return target_directory

def inject_jam_into_folder(java_folder_path, id, jam_file):
    if not os.path.exists(java_folder_path):
        logger.error("Java folder path not valid.")
        raise Exception("Invalid Java folder path.")
    if not os.path.exists(os.path.join(java_folder_path, f"{int(id):02}")):
        logger.warning(f"Folder with ID {id} doesn't exist. Skipping.")
        return
    with open(os.path.join(java_folder_path, f"{int(id):02}", "jam"), "w", encoding="cp932") as f:
        f.write(jam_file)
    logger.debug(f"Injected JAM into folder {id}.")
