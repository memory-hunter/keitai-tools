import os
import logging
from util.jam_utils import parse_props_plaintext
from util.constants import ENCODINGS
from urllib.parse import urlparse, parse_qs

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def post_process_SIMPLE(output_folder_path):
    """
    This function is a postprocessing script for the SIMPLE games. Sometimes, their links have 'dljar.jar' in them
    which is valid, but then one of the link arguments have the real name. This script will fix that by renaming
    the 'dljar.jar' to the real name.
    """
    logger.debug("Postprocessing SIMPLE games name pattern.")
    for root, _, files in os.walk(output_folder_path):
        for file in files:
            if 'dljar' in file and file.endswith('.jam'):
                for encoding in ENCODINGS:
                    try:
                        file_content = open(os.path.join(root, file), 'r', encoding=encoding).read()
                        jam_props = parse_props_plaintext(file_content)
                        package_url = jam_props.get('PackageURL', None) if jam_props else None
                        if package_url:
                            url_parsed = parse_qs(urlparse(package_url).query)
                            real_name = url_parsed.get('f', None)[0] if url_parsed else None
                            if real_name:
                                os.replace(os.path.join(root, file), os.path.join(root, real_name + '.jam'))
                                for ext in ['.jar', '.sp', '.sdf']:
                                    path = os.path.join(root, file.replace('.jam', ext))
                                    if os.path.exists(path):
                                        os.replace(path, os.path.join(root, real_name + ext))
                            logger.info(f"Renamed: {file} -> {real_name}")
                        break
                    except UnicodeDecodeError:
                        logger.debug(f"Could not decode {file} with encoding {encoding}, trying next encoding.")
                        continue
                else:
                    logger.warning(f"Could not decode {file} with any encoding. Skipping.")
                    continue

def post_process_konami(output_folder_path):
    logger.debug("Postprocessing Konami games name pattern.")
    for root, _, files in os.walk(output_folder_path):
        for file in files:
            if file.endswith('.jam'):
                for encoding in ENCODINGS:
                    try:
                        file_content = open(os.path.join(root, file), 'r', encoding=encoding).read()
                        jam_props = parse_props_plaintext(file_content)
                        package_url = jam_props.get('PackageURL', None) if jam_props else None
                        if package_url:
                            url_parsed = parse_qs(urlparse(package_url).query)
                            mid = url_parsed.get('appliname', None)
                            if mid is not None:
                                real_name = url_parsed.get('appliname', None)[0] if url_parsed else None
                                if real_name:
                                    real_name = real_name.split('.')[0]
                                    os.replace(os.path.join(root, file), os.path.join(root, real_name + '.jam'))
                                    for ext in ['.jar', '.sp', '.sdf']:
                                        path = os.path.join(root, file.replace('.jam', ext))
                                        if os.path.exists(path):
                                            os.replace(path, os.path.join(root, real_name + ext))
                                    logger.info(f"Renamed: {file} -> {real_name}")
                                    break
                        break
                    except UnicodeDecodeError:
                        logger.debug(f"Could not decode {file} with encoding {encoding}, trying next encoding.")
                        continue
                else:
                    logger.warning(f"Could not decode {file} with any encoding. Skipping.")
                    continue

def post_process_sonic_cafe(output_folder_path):
    logger.debug("Postprocessing Sonic Cafe games name pattern.")
    for root, _, files in os.walk(output_folder_path):
        for file in files:
            if file.endswith('.jam'):
                for encoding in ENCODINGS:
                    try:
                        file_content = open(os.path.join(root, file), 'r', encoding=encoding).read()
                        jam_props = parse_props_plaintext(file_content)
                        package_url = jam_props.get('PackageURL', None) if jam_props else None
                        if package_url:
                            url_parsed = parse_qs(urlparse(package_url).query)
                            mid = url_parsed.get('tgt', None)
                            if mid is not None:
                                real_name = url_parsed.get('tgt', None)[0] if url_parsed else None
                                if real_name:
                                    real_name = real_name.split('.')[0]
                                    os.replace(os.path.join(root, file), os.path.join(root, real_name + '.jam'))
                                    for ext in ['.jar', '.sp', '.sdf']:
                                        path = os.path.join(root, file.replace('.jam', ext))
                                        if os.path.exists(path):
                                            os.replace(path, os.path.join(root, real_name + ext))
                                    logger.info(f"Renamed: {file} -> {real_name}")
                                    break
                        break
                    except UnicodeDecodeError:
                        logger.debug(f"Could not decode {file} with encoding {encoding}, trying next encoding.")
                        continue
                else:
                    logger.warning(f"Could not decode {file} with any encoding. Skipping.")
                    continue

def post_process_genki(output_folder_path):
    logger.debug("Postprocessing Genki games name pattern.")
    for root, _, files in os.walk(output_folder_path):
        for file in files:
            if file.endswith('.jam'):
                for encoding in ENCODINGS:
                    try:
                        file_content = open(os.path.join(root, file), 'r', encoding=encoding).read()
                        jam_props = parse_props_plaintext(file_content)
                        package_url = jam_props.get('PackageURL', None) if jam_props else None
                        if package_url:
                            url_parsed = parse_qs(urlparse(package_url).query)
                            mid = url_parsed.get('name', None)
                            if mid is not None:
                                real_name = url_parsed.get('name', None)[0] if url_parsed else None
                                if real_name:
                                    real_name = real_name.split('.')[0]
                                    os.replace(os.path.join(root, file), os.path.join(root, real_name + '.jam'))
                                    for ext in ['.jar', '.sp', '.sdf']:
                                        path = os.path.join(root, file.replace('.jam', ext))
                                        if os.path.exists(path):
                                            os.replace(path, os.path.join(root, real_name + ext))
                                    logger.info(f"Renamed: {file} -> {real_name}")
                                    break
                        break
                    except UnicodeDecodeError:
                        logger.debug(f"Could not decode {file} with encoding {encoding}, trying next encoding.")
                        continue
                else:
                    logger.warning(f"Could not decode {file} with any encoding. Skipping.")
                    continue
