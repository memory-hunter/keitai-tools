from phonetypes.PhoneType import PhoneType
import os
import logging
import shutil
from util.jam_utils import parse_valid_name, fmt_spsize_header, parse_props_plaintext, find_plausible_keywords_for_validity
from util.structure_utils import create_target_folder

logger = logging.getLogger(__name__)

class ModernPType(PhoneType):
    """
    A class to represent a Modern Panasonic file structure type, and its extraction method.

    Description:
    - Top folder contains 3 folders: adf, jar, sp
    - in adf, jar and sp folders, there are numbered files and each are associated with each other across folders
    """

    def extract(self, top_folder_directory):
        """
        Extract games from the top folder directory in a Modern Panasonic phone file structure.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        target_directory = create_target_folder(top_folder_directory)

        adf_folder = os.path.join(top_folder_directory, "adf")
        adf_files = os.listdir(adf_folder)

        for adf_file in adf_files:
            logger.info('-' * 80)

            try:
                adf_index = int(adf_file)
            except ValueError:
                logger.warning(f"ADF file '{adf_file}' has a non-numeric name. Searching for a valid index.")
                adf_index = None
                for i in range(1, 1000):
                    if os.path.exists(os.path.join(adf_folder, str(i))):
                        adf_index = i
                        break

            jar_file = os.path.join(top_folder_directory, "jar", str(adf_index))
            sp_file = os.path.join(top_folder_directory, "sp", str(adf_index))
            old_name = adf_file
            adf_file = open(os.path.join(adf_folder, adf_file), 'rb').read()

            if not find_plausible_keywords_for_validity(adf_file):
                logger.warning(f"{old_name} does not contain all required keywords. Skipping.")
                continue

            for offset in self.plaintext_cutoff_offsets:
                if b'\x00' in adf_file[offset:] or len(adf_file[offset:]) == 0:
                    logger.debug(f"Plaintext cutoff not good for offset {offset}. Trying next offset.")
                    continue
                else:
                    logger.debug(f"Plaintext cutoff found at offset {offset}.")
                    adf_file = adf_file[offset:]
                    for encoding in self.encodings:
                        try:
                            adf_file = adf_file.decode(encoding)
                            used_encoding = encoding
                            break
                        except UnicodeDecodeError:
                            logger.debug(f"UnicodeDecodeError with {encoding}. Trying next encoding.")
                    else:
                        logger.warning("Could not decode ADF file. Skipping.")
                        return
                    break
            else:
                logger.warning("Plaintext cutoff not found. Skipping.")
                return

            jam_props = parse_props_plaintext(adf_file)

            app_name = None
            package_url = None
            try:
                package_url = jam_props['PackageURL']
            except KeyError:
                logger.warning(f"No PackageURL found in ADF file {old_name}.")

            if package_url:
                try:
                    app_name = parse_valid_name(package_url)
                except ValueError as e:
                    logger.warning(e.args[0])

            if not app_name:
                package_url_candidates = [value for value in jam_props.values() if value.find('http') != -1 and value.find(' ') == -1]
                for package_url in package_url_candidates:
                    try:
                        app_name = parse_valid_name(package_url)
                    except ValueError as e:
                        logger.warning(e.args[0])
                if app_name is None:
                    logger.warning(f"No valid app name found in {adf_index}. Using base name.")
                    app_name = 'adf' + str(adf_index)

            if os.path.exists(os.path.join(target_directory, f"{app_name}.jam")):
                logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                app_name = f"{app_name}_{self.duplicate_count+1}"
                self.duplicate_count += 1

            with open(os.path.join(target_directory, f"{app_name}.jam"), 'w', encoding=used_encoding) as jam_file:
                jam_file.write(adf_file)

            if os.path.exists(jar_file):
                with open(jar_file, 'rb') as jar_file:
                    with open(os.path.join(target_directory, f"{app_name}.jar"), 'wb') as target_jar_file:
                        target_jar_file.write(jar_file.read())

            if os.path.exists(sp_file):
                with open(sp_file, 'rb') as sp_file:
                    sp_size_list = jam_props['SPsize'].split(',')
                    sp_size_list = [int(sp_size) for sp_size in sp_size_list]
                    sp_header = fmt_spsize_header(sp_size_list)
                    with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                        f.write(sp_header)
                        f.write(sp_file.read())

            logger.info(f"Processed: {str(adf_index)} -> {app_name}")

    def test_structure(self, top_folder_directory):
        """
        Test the structure of the top folder directory to see if it is of Modern Panasonic file structure type.

        :param top_folder_directory: Top folder directory to test the structure of.
        """
        required_folders = ["adf", "jar", "sp"]

        folders_list = os.listdir(top_folder_directory)
        folders_list = [folder.lower() for folder in folders_list]

        for folder in required_folders:
            if folder.lower() not in folders_list:
                return None

        for folder in required_folders:
            folder_path = os.path.join(top_folder_directory, folder)
            folder_contents = os.listdir(folder_path)

            if not any(item.isdigit() for item in folder_contents):
                return None

        return "ModernP"
