from phonetypes.PhoneType import PhoneType
from util.jam_utils import find_plausible_keywords_for_validity, parse_props_plaintext, parse_valid_name, remove_garbage_so, fmt_spsize_header
from util.structure_utils import create_target_folder
from util.verify import *
import os
import logging

logger = logging.getLogger(__name__)

class SOType(PhoneType):
    """
    A class to represent a SO phone type of structure with its extraction method.

    Description:
    - Top folder contains .apl and .scp files with same names.
    - .scp files are direct .sp files.
    - .apl file contains headers and contents of (not limited to these, since other files need to be discovered):
        - jam file
        - sdf file
        - icon160 file
        - icon48 file
        - jar file
    """

    def extract(self, top_folder_directory):
        """
        Extract games from the top folder directory in a SO phone file structure.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        # Mostly contributed by kagekiyo

        def process_triplet(name, current_directory):
            logger.info('-' * 80)
            dat_path = os.path.join(current_directory, f"{name}.dat")
            jar_path = os.path.join(current_directory, f"{name}.jar")
            if not os.path.isfile(jar_path):
                logger.warning(f"{name} does not have a JAR file. Skipping.")
                return
            scr_path = os.path.join(current_directory, f"{name}.scr")

            with open(dat_path, 'rb') as file:
                dat_content = file.read()

            if not find_plausible_keywords_for_validity(dat_content):
                logger.warning(f"{name} does not contain all required keywords. Skipping.")
                return

            used_offset = -1
            ok = False
            for offset in self.so_type_offsets:
                jam_size = 0
                indent = offset + jam_size
                for i in range(5):
                    indent = indent + jam_size
                    # "any" etc may occasionally be inserted, causing the indent to shift
                    if dat_content[indent:indent + 3] == b"any":
                        indent += 3
                        i-=1
                        continue
                    indent += 2
                    jam_size = int.from_bytes(dat_content[indent - 2 : indent], "little") - 0x4000
                    jam_content = dat_content[indent : indent + jam_size]
                    if jam_size > 0x30 and find_plausible_keywords_for_validity(jam_content):
                        ok = True
                        break
                else:
                    logger.debug(f"0x{offset:X} is not a valid offset for {name}. Trying next offset.")
                if ok:
                    logger.debug(f"Valid keywords found. Using offset 0x{offset:X}")
                    used_offset = offset
                    break
            else:
                logger.warning(f"{name} does not contain a valid JAM file. Skipping.")
                return

            jam_file = None
            for encoding in self.encodings:
                try:
                    jam_file = jam_content.decode(encoding)
                    used_encoding = encoding
                    break
                except UnicodeDecodeError:
                    logger.debug(f"UnicodeDecodeError with {encoding}. Trying next encoding.")
            else:
                logger.warning(f"Could not read JAM file for {name}. Skipping.")
                return

            jam_props = parse_props_plaintext(jam_file)

            package_url = None
            try:
                package_url = jam_props['PackageURL']
            except KeyError:
                logger.warning(f"No PackageURL found in {name}.")

            app_name = None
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
                    logger.warning(f"No valid app name found in {name}. Using base name.")
                    app_name = f'{os.path.basename(name)}'

            if os.path.exists(os.path.join(target_directory, app_name+".jam")):
                logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                app_name = f"{app_name}_{self.duplicate_count+1}"
                self.duplicate_count += 1
            new_jam_path = os.path.join(target_directory, app_name+".jam")
            with open(new_jam_path, 'w', encoding=used_encoding) as f:
                f.write(jam_file)

            if os.path.exists(jar_path):
                if used_offset in self.so_no_garb_offsets:
                    jar_data = open(jar_path, 'rb').read()
                    jar_signature_index = jar_data.find(b"PK\x03\x04")
                    if jar_signature_index == -1:
                        jar_signature_index = jar_data.find(b"PK\x07\x08")
                    if jar_signature_index != -1:
                        jar_data = jar_data[jar_signature_index:]
                else:
                    jar_data = remove_garbage_so(open(jar_path, 'rb').read())

                if not verify_jar(jar_data):
                    logger.warning(f"JAR is corrupted for {name}. Skipping.")
                    return

                new_jar_path = os.path.join(target_directory, app_name+".jar")
                with open(new_jar_path, 'wb') as f:
                    f.write(jar_data)
            else:
                logger.warning(f"{name} doesn't have a JAR file. Skipping.")
                return

            if os.path.exists(scr_path):
                sp_data = open(scr_path, 'rb').read()

                header_type = sp_data[0x1E]
                if header_type in [1,2]:
                    sp_data = remove_garbage_so(open(scr_path, 'rb').read(), header=0x20+0x16)
                else:
                    sp_data = remove_garbage_so(open(scr_path, 'rb').read())

                sp_path = os.path.join(target_directory, app_name+".sp")
                with open(sp_path, 'wb') as f:
                    sp_size_list = jam_props['SPsize'].split(',')
                    sp_size_list = [int(sp_size) for sp_size in sp_size_list]
                    header = fmt_spsize_header(sp_size_list)
                    f.write(header)
                    f.write(sp_data)

            logger.info(f"Processed: {name} -> {app_name}")

        target_directory = create_target_folder(top_folder_directory)

        for file in os.listdir(top_folder_directory):
            if file.endswith('.dat'):
                process_triplet(os.path.splitext(file)[0], top_folder_directory)

        for folder in ['new', 'old']:
            subdir = os.path.join(top_folder_directory, folder)
            if os.path.exists(subdir):
                for file in os.listdir(subdir):
                    if file.endswith('.dat'):
                        process_triplet(os.path.splitext(file)[0], subdir)

    def test_structure(self, top_folder_directory):
        """
        Test the structure of the top folder directory to see if it is of SO type.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        for file in os.listdir(top_folder_directory):
            if file.endswith('.dat'):
                if os.path.exists(os.path.join(top_folder_directory, file.replace('.dat', '.jar'))) or os.path.exists(os.path.join(top_folder_directory, file.replace('.dat', '.scr'))):
                    return "SO"

        return None
