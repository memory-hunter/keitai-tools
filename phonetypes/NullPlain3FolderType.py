from phonetypes.PhoneType import PhoneType
import os
import logging
import shutil
from util.jam_utils import parse_valid_name, parse_props_00, parse_props_plaintext, fmt_plaintext_jam, fmt_spsize_header
from util.structure_utils import create_target_folder

logger = logging.getLogger(__name__)

class NullPlain3FolderType(PhoneType):
    """
    A class to represent a phone with null delimited adf OR plaintext adf, using 3 folder, and its extraction method.

    Description:
    - Top folder contains 3 folders: adf, jar, sp
    - in adf folder, there are adfX or adffileX files, where X is the index
    - in jar folder, there are jarX files, where X is the index
    - in sp folder, there are spX files, where X is the index
    """

    def extract(self, top_folder_directory):
        target_directory = create_target_folder(top_folder_directory)

        for jar_file in os.listdir(os.path.join(top_folder_directory, "jar")):
            if not jar_file.lower().startswith("jar"):
                continue
            jar_index = jar_file[3:]

            adf_file_path = os.path.join(top_folder_directory, "adf", f"adf{jar_index}")
            adffile_file_path = os.path.join(top_folder_directory, "adf", f"adffile{jar_index}")
            sp_file_path = os.path.join(top_folder_directory, "sp", f"sp{jar_index}")

            using_adf = False

            if os.path.exists(adffile_file_path):
                adf_file_path = adffile_file_path
            elif not os.path.exists(adf_file_path):
                continue
            else:
                using_adf = True

            logger.info('-' * 80)

            jam_props = None

            if using_adf:
                for offset in self.null_type_offsets:
                    try:
                        adf_content = open(adf_file_path, 'rb').read()
                        jam_props = parse_props_00(adf_content, offset[0], offset[1])
                        if not all(jam_props.values()) or any(len(value) == 0 for value in jam_props.values()):
                            raise ValueError("Empty value found in JAM properties.")
                        if " " in jam_props['PackageURL']:
                            raise ValueError("Space found in PackageURL.")
                        break
                    except Exception as e:
                        logger.debug(f"Not good with offset {offset}. Trying next offset.")
                        logger.debug(f"    - {e.args[0]}")
                else:
                    logger.warning(f"Could not read ADF file {os.path.basename(adf_file_path)}.")

                if jam_props is None:
                    logger.warning(f"Could not read properties for ADF file {os.path.basename(adf_file_path)}. Skipping.")
                    continue

                app_name = None
                try:
                    app_name = parse_valid_name(jam_props['PackageURL'])
                except ValueError as e:
                    logger.warning(e.args[0])

                if not app_name:
                    logger.warning(f"No valid app name found in {os.path.basename(adf_file_path)}. Using base name.")
                    app_name = f'{os.path.splitext(os.path.basename(adf_file_path))[0]}'

                if os.path.exists(os.path.join(target_directory, f"{app_name}.jam")):
                    logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                    app_name = f"{app_name}_{self.duplicate_count+1}"
                    self.duplicate_count += 1

                jar_size = os.path.getsize(os.path.join(top_folder_directory, "jar", jar_file))
                jam_props['AppSize'] = jar_size

                new_jam_content = fmt_plaintext_jam(jam_props)

                for encoding in self.encodings:
                    try:
                        with open(os.path.join(target_directory, f"{app_name}.jam"), 'w', encoding=encoding) as f:
                            f.write(new_jam_content)
                        break
                    except UnicodeEncodeError:
                        logger.debug(f"UnicodeEncodeError with {encoding}. Trying next encoding.")
                else:
                    logger.warning(f"Could not write JAM file {os.path.join(target_directory, f'{app_name}.jam')}. Skipping.")
                    continue

                shutil.copyfile(os.path.join(top_folder_directory, "jar", jar_file), os.path.join(target_directory, f"{app_name}.jar"))

                if os.path.exists(sp_file_path):
                    sp_size_list = jam_props['SPsize'].split(',')
                    sp_size_list = [int(sp_size) for sp_size in sp_size_list]
                    sp_header = fmt_spsize_header(sp_size_list)
                    with open(sp_file_path, 'rb') as sp:
                        with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                            f.write(sp_header)
                            f.write(sp.read())
            else:
                for encoding in self.encodings:
                    try:
                        adf_content = open(adf_file_path, 'r', encoding=encoding).read()
                        jam_props = parse_props_plaintext(adf_content)
                        used_encoding = encoding
                        break
                    except UnicodeDecodeError:
                        logger.debug(f"UnicodeDecodeError with {encoding}. Trying next encoding.")
                    if encoding == self.encodings[-1]:
                        logger.warning(f"Could not read ADF file {os.path.basename(adf_file_path)}.")
                        break

                if jam_props is None:
                    logger.warning(f"Could not read properties for ADF file {os.path.basename(adf_file_path)}. Skipping.")
                    continue

                app_name = None
                try:
                    app_name = parse_valid_name(jam_props['PackageURL'])
                except ValueError as e:
                    logger.warning(e.args[0])

                if not app_name:
                    logger.warning(f"No valid app name found in {os.path.basename(adf_file_path)}. Using base name.")
                    app_name = f'{os.path.splitext(os.path.basename(adf_file_path))[0]}'

                if os.path.exists(os.path.join(target_directory, f"{app_name}.jam")):
                    logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                    app_name = f"{app_name}_{self.duplicate_count+1}"
                    self.duplicate_count += 1

                shutil.copyfile(adf_file_path, os.path.join(target_directory, f"{app_name}.jam"))
                shutil.copyfile(os.path.join(top_folder_directory, "jar", jar_file), os.path.join(target_directory, f"{app_name}.jar"))
                if os.path.exists(sp_file_path):
                    sp_size_list = jam_props['SPsize'].split(',')
                    sp_size_list = [int(sp_size) for sp_size in sp_size_list]
                    sp_header = fmt_spsize_header(sp_size_list)
                    with open(sp_file_path, 'rb') as sp:
                        with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                            f.write(sp_header)
                            f.write(sp.read())

            logger.info(f"Processed: {os.path.basename(adf_file_path)} -> {app_name}")

    def test_structure(self, top_folder_directory):
        """
        Test the structure of the top folder directory to see if it is of this type.

        :param top_folder_directory: Top folder directory to extract games from.
        """

        required_folders = ["adf", "jar", "sp"]

        folders_list = os.listdir(top_folder_directory)
        folders_list = [folder.lower() for folder in folders_list]

        for folder in required_folders:
            if folder.lower() not in folders_list:
                return None

        sp_folder_path = os.path.join(top_folder_directory, "sp")
        sp_folders = os.listdir(sp_folder_path)
        for folder in sp_folders:
            if os.path.isdir(os.path.join(sp_folder_path, folder)):
                return None

        for folder in required_folders:
            folder_path = os.path.join(top_folder_directory, folder)
            folder_files = os.listdir(folder_path)

            valid_file_found = False
            for file in folder_files:
                if file.lower().startswith(folder) and os.path.isfile(os.path.join(folder_path, file)):
                    suffix = file[len(folder):]
                    if suffix.isdigit():
                        valid_file_found = True
                        break

            if not valid_file_found:
                return None

        return "NullPlain3Folder"
