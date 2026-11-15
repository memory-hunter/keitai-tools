#!/usr/bin/env python3
import os
import logging
import argparse
from util.structure_utils import get_output_folder_name
from util.log import setup_logging
from util.postprocess import *
from phonetypes import DFType, SHType, Null3FolderType, ModernNType, NullPlain3FolderType, NullPlain3FolderCSPType, ModernPType, SOType, SHOldType, MType

logger = logging.getLogger(__name__)

PHONE_TYPES = {
    "SH": SHType.SHType,
    "Null3Folder": Null3FolderType.Null3FolderType,
    "ModernN": ModernNType.ModernNType,
    "NullPlain3Folder": NullPlain3FolderType.NullPlain3FolderType,
    "NullPlain3FolderCSP": NullPlain3FolderCSPType.NullPlain3FolderCSPType,
    "ModernP": ModernPType.ModernPType,
    "SO": SOType.SOType,
    "SHOld": SHOldType.SHOldType,
    "D/F": DFType.DFType,
    "M": MType.MType,
}

POSTPROCESS_OPTIONS = {
    (post_process_SIMPLE, "Rename SIMPLE games (use if you see many 'dljar' files)"),
    (post_process_konami, "Rename Konami games by using the 'appliname' field in the link"),
    (post_process_sonic_cafe, "Rename Sonic Cafe games by using 'tgt' field in the link"),
    (post_process_genki, "Rename Genki games by using 'name' field in the link"),
}

def get_phone_type(directory, idx=-1):
    if idx != -1:
        return PHONE_TYPES[idx]
    for name, cls in PHONE_TYPES.items():
        if cls().test_structure(directory):
            return name, cls()
    return None, None

def main():
    parser = argparse.ArgumentParser(description='Process a directory of keitai apps into emulator-ready format.')
    parser.add_argument('top_folder_directory', help='Top folder directory containing keitai apps.')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose mode.')
    args = parser.parse_args()

    setup_logging(verbose=args.verbose)

    phone_type_name, phone_type_instance = get_phone_type(args.top_folder_directory)
    if not phone_type_instance:
        logger.error(f"Directory {args.top_folder_directory} does not match any known phone type.")
        return

    logger.info(f"Detected phone type: {phone_type_name}. Extracting...")
    try:
        phone_type_instance.extract(os.path.abspath(args.top_folder_directory))
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        print("If you think the phone type was misdetected")
        print("Please enter a possible phone type:")
        temptypes = dict(enumerate(PHONE_TYPES.keys()))
        for i, type in temptypes.items():
            print(f"{i}: {type}")
        type = input("Which type: ")
        phone_type_instance = get_phone_type(args.top_folder_directory, temptypes[int(type)])
        if not phone_type_instance:
            logger.error(f"Directory {args.top_folder_directory} does not match the entered phone type.")
            return
        phone_type_instance().extract(os.path.abspath(args.top_folder_directory))
    output_folder = os.path.abspath(os.path.join(args.top_folder_directory, os.pardir, get_output_folder_name()))
    jam_utils_logger = logging.getLogger('util.jam_utils')
    prev_level = jam_utils_logger.level
    jam_utils_logger.setLevel(logging.INFO)
    for func, _ in POSTPROCESS_OPTIONS:
        func(output_folder)
    jam_utils_logger.setLevel(prev_level)

    logger.info("Processing finished without errors.")

if __name__ == '__main__':
    main()
