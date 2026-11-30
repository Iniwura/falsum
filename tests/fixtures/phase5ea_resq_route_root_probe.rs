// FALSUM Phase5EA behavioral characterization probe.
 // Runs only in a disposable checkout of the pinned ResQ source.
 // It signs telemetry correctly but intentionally supplies no route-membership proof.

use anchor_lang::{AccountDeserialize, InstructionData, ToAccountMetas};
use solana_account_info::AccountInfo;
use solana_instruction::{AccountMeta, Instruction as SolanaInstruction};
use solana_program_entrypoint::ProgramResult;
use solana_program_test::{processor, ProgramTest};
use solana_pubkey::Pubkey as SolanaPubkey;
use solana_sdk::program_error::ProgramError;
use solana_sdk::{signature::Keypair, signer::Signer, sysvar::clock::Clock};
use solana_transaction::Transaction;

use resq_gating::LocationAttestation;

#[allow(unsafe_code)]
fn process_instruction(
    program_id: &SolanaPubkey,
    accounts: &[AccountInfo],
    data: &[u8],
) -> ProgramResult {
    let program_id = anchor_pubkey(*program_id);
    resq_gating::entry(
        &program_id,
        unsafe { std::mem::transmute::<&[AccountInfo], &[AccountInfo]>(accounts) },
        data,
    )
    .map_err(|err| ProgramError::from(u64::from(err)))
}

fn sdk_pubkey(value: anchor_lang::prelude::Pubkey) -> SolanaPubkey {
    SolanaPubkey::new_from_array(value.to_bytes())
}

fn anchor_pubkey(value: SolanaPubkey) -> anchor_lang::prelude::Pubkey {
    anchor_lang::prelude::Pubkey::new_from_array(value.to_bytes())
}

fn sdk_account_metas(value: Vec<anchor_lang::prelude::AccountMeta>) -> Vec<AccountMeta> {
    value
        .into_iter()
        .map(|meta| {
            let pubkey = sdk_pubkey(meta.pubkey);
            if meta.is_writable {
                AccountMeta::new(pubkey, meta.is_signer)
            } else {
                AccountMeta::new_readonly(pubkey, meta.is_signer)
            }
        })
        .collect()
}

fn permit_pda(permit_id: &[u8; 32]) -> (SolanaPubkey, u8) {
    SolanaPubkey::find_program_address(
        &[b"airspace_permit".as_ref(), permit_id.as_ref()],
        &sdk_pubkey(resq_gating::id()),
    )
}

fn attestation_pda(permit: &SolanaPubkey, waypoint_index: u16) -> (SolanaPubkey, u8) {
    SolanaPubkey::find_program_address(
        &[
            b"location_attestation",
            permit.as_ref(),
            &waypoint_index.to_le_bytes(),
        ],
        &sdk_pubkey(resq_gating::id()),
    )
}

fn pack_telemetry_payload(
    permit_id: &[u8; 32],
    waypoint_index: u16,
    latitude: f64,
    longitude: f64,
    altitude: f32,
    timestamp: i64,
) -> Vec<u8> {
    let mut message = Vec::with_capacity(62);
    message.extend_from_slice(permit_id);
    message.extend_from_slice(&waypoint_index.to_le_bytes());
    message.extend_from_slice(&latitude.to_le_bytes());
    message.extend_from_slice(&longitude.to_le_bytes());
    message.extend_from_slice(&altitude.to_le_bytes());
    message.extend_from_slice(&timestamp.to_le_bytes());
    message
}

fn build_ed25519_ix(
    pubkey: [u8; 32],
    signature: [u8; 64],
    message: &[u8],
) -> SolanaInstruction {
    const PUBKEY_OFFSET: u16 = 16;
    const SIG_OFFSET: u16 = 48;
    const MSG_OFFSET: u16 = 112;
    const NO_INDEX: u16 = 0xFFFF;

    let mut data = Vec::with_capacity(112 + message.len());
    data.push(1);
    data.push(0);
    data.extend_from_slice(&SIG_OFFSET.to_le_bytes());
    data.extend_from_slice(&NO_INDEX.to_le_bytes());
    data.extend_from_slice(&PUBKEY_OFFSET.to_le_bytes());
    data.extend_from_slice(&NO_INDEX.to_le_bytes());
    data.extend_from_slice(&MSG_OFFSET.to_le_bytes());
    data.extend_from_slice(&(message.len() as u16).to_le_bytes());
    data.extend_from_slice(&NO_INDEX.to_le_bytes());
    data.extend_from_slice(&pubkey);
    data.extend_from_slice(&signature);
    data.extend_from_slice(message);

    SolanaInstruction {
        program_id: sdk_pubkey(solana_program::ed25519_program::ID),
        accounts: vec![],
        data,
    }
}

fn initialize_permit_ix(
    operator: &SolanaPubkey,
    permit: &SolanaPubkey,
    permit_id: [u8; 32],
    drone: SolanaPubkey,
    route_root: [u8; 32],
) -> SolanaInstruction {
    let data = resq_gating::instruction::InitializePermit {
        permit_id,
        drone_pubkey: anchor_pubkey(drone),
        route_root,
    }
    .data();

    let accounts = resq_gating::accounts::InitializePermit {
        permit: anchor_pubkey(*permit),
        operator: anchor_pubkey(*operator),
        system_program: anchor_lang::system_program::ID,
    }
    .to_account_metas(None);

    SolanaInstruction {
        program_id: sdk_pubkey(resq_gating::id()),
        accounts: sdk_account_metas(accounts),
        data,
    }
}

fn submit_attestation_ix(
    permit: &SolanaPubkey,
    attestation: &SolanaPubkey,
    payer: &SolanaPubkey,
    latitude: f64,
    longitude: f64,
    altitude: f32,
    timestamp: i64,
    signature: [u8; 64],
) -> SolanaInstruction {
    let data = resq_gating::instruction::SubmitAttestation {
        latitude,
        longitude,
        altitude,
        timestamp,
        signature,
    }
    .data();

    let accounts = resq_gating::accounts::SubmitAttestation {
        permit: anchor_pubkey(*permit),
        attestation: anchor_pubkey(*attestation),
        payer: anchor_pubkey(*payer),
        instructions_sysvar: solana_instructions_sysvar::ID,
        system_program: anchor_lang::system_program::ID,
    }
    .to_account_metas(None);

    SolanaInstruction {
        program_id: sdk_pubkey(resq_gating::id()),
        accounts: sdk_account_metas(accounts),
        data,
    }
}

#[tokio::test]
async fn attestation_without_route_membership_proof_is_accepted_characterization() {
    let program = ProgramTest::new(
        "resq_gating",
        sdk_pubkey(resq_gating::id()),
        processor!(process_instruction),
    );
    let (banks_client, payer, recent_blockhash) = program.start().await;

    let permit_id = [77u8; 32];
    let drone = Keypair::new();
    // Arbitrary nonzero root. No route leaves or Merkle proof are supplied.
    let route_root = [0xA5u8; 32];
    let (permit, _) = permit_pda(&permit_id);
    let initialize = initialize_permit_ix(
        &payer.pubkey(),
        &permit,
        permit_id,
        drone.pubkey(),
        route_root,
    );

    let mut init_tx = Transaction::new_with_payer(&[initialize], Some(&payer.pubkey()));
    init_tx.sign(&[&payer], recent_blockhash);
    banks_client.process_transaction(init_tx).await.unwrap();

    let waypoint_index = 0u16;
    let (attestation, _) = attestation_pda(&permit, waypoint_index);
    let clock: Clock = banks_client.get_sysvar().await.unwrap();
    let timestamp = clock.unix_timestamp;
    let latitude = 1.0_f64;
    let longitude = 2.0_f64;
    let altitude = 10.0_f32;

    let message = pack_telemetry_payload(
        &permit_id,
        waypoint_index,
        latitude,
        longitude,
        altitude,
        timestamp,
    );
    let signature: [u8; 64] = drone.sign_message(&message).into();
    let ed25519_ix = build_ed25519_ix(drone.pubkey().to_bytes(), signature, &message);
    let submit_ix = submit_attestation_ix(
        &permit,
        &attestation,
        &payer.pubkey(),
        latitude,
        longitude,
        altitude,
        timestamp,
        signature,
    );

    let mut submit_tx = Transaction::new_with_payer(
        &[ed25519_ix, submit_ix],
        Some(&payer.pubkey()),
    );
    let latest_blockhash = banks_client.get_latest_blockhash().await.unwrap();
    submit_tx.sign(&[&payer], latest_blockhash);

    let result = banks_client.process_transaction(submit_tx).await;
    assert!(
        result.is_ok(),
        "Pinned ResQ source unexpectedly rejected a valid drone attestation without a route-membership proof: {result:?}"
    );

    let account = banks_client.get_account(attestation).await.unwrap().unwrap();
    let record: LocationAttestation =
        LocationAttestation::try_deserialize(&mut account.data.as_slice()).unwrap();
    assert_eq!(record.permit, anchor_pubkey(permit));
    assert_eq!(record.waypoint_index, waypoint_index);
    assert_eq!(record.latitude, latitude);
    assert_eq!(record.longitude, longitude);
    assert_eq!(record.altitude, altitude);
    assert_eq!(record.timestamp, timestamp);
    assert_eq!(record.signature, signature);
}
