// FALSUM Phase5EA behavioral characterization probe.
 // Runs only in a disposable checkout of the pinned ResQ source.
 // It characterizes current behavior; it is not a desired-security assertion.

use anchor_lang::{InstructionData, ToAccountMetas};
use solana_account_info::AccountInfo;
use solana_instruction::{AccountMeta, Instruction as SolanaInstruction};
use solana_program_entrypoint::ProgramResult;
use solana_program_test::{processor, ProgramTest};
use solana_pubkey::Pubkey as SolanaPubkey;
use solana_sdk::program_error::ProgramError;
use solana_sdk::{signature::Keypair, signer::Signer, sysvar::clock::Clock};
use solana_system_interface::instruction as system_instruction;
use solana_transaction::Transaction as SolanaTransaction;

use resq_airspace::state::airspace_account::AccessPolicy;

#[allow(unsafe_code)]
fn process_instruction(
    program_id: &SolanaPubkey,
    accounts: &[AccountInfo],
    data: &[u8],
) -> ProgramResult {
    let program_id = anchor_pubkey(*program_id);
    resq_airspace::entry(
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

fn str_to_bytes32(value: &str) -> [u8; 32] {
    let mut bytes = [0u8; 32];
    let source = value.as_bytes();
    let len = source.len().min(32);
    bytes[..len].copy_from_slice(&source[..len]);
    bytes
}

fn airspace_pda(property_id: &[u8; 32]) -> (SolanaPubkey, u8) {
    SolanaPubkey::find_program_address(
        &[b"airspace", property_id],
        &sdk_pubkey(resq_airspace::id()),
    )
}

fn initialize_property_ix(
    owner: &SolanaPubkey,
    airspace: &SolanaPubkey,
    treasury: &SolanaPubkey,
    property_id: [u8; 32],
    polygon: [[i64; 2]; 8],
) -> SolanaInstruction {
    let data = resq_airspace::instruction::InitializeProperty {
        property_id,
        min_alt_m: 0,
        max_alt_m: 100,
        poly: polygon,
        vertex_count: 4,
        policy: AccessPolicy::Open,
        fee_lamports: 0,
        treasury: anchor_pubkey(*treasury),
    }
    .data();

    let accounts = resq_airspace::accounts::InitializeProperty {
        owner: anchor_pubkey(*owner),
        airspace: anchor_pubkey(*airspace),
        system_program: anchor_lang::system_program::ID,
    }
    .to_account_metas(None);

    SolanaInstruction {
        program_id: sdk_pubkey(resq_airspace::id()),
        accounts: sdk_account_metas(accounts),
        data,
    }
}

fn record_crossing_ix(
    drone: &SolanaPubkey,
    airspace: &SolanaPubkey,
    treasury: &SolanaPubkey,
    crossed_at: i64,
) -> SolanaInstruction {
    let data = resq_airspace::instruction::RecordCrossing {
        lat: 407_128_000,   // 40.7128 degrees: outside the test polygon
        lon: -740_060_000,  // -74.0060 degrees: outside the test polygon
        alt_m: 50,          // within the configured 0..=100 m altitude range
        crossed_at,
    }
    .data();

    let accounts = resq_airspace::accounts::RecordCrossing {
        drone: anchor_pubkey(*drone),
        airspace: anchor_pubkey(*airspace),
        permit: None,
        treasury: anchor_pubkey(*treasury),
        system_program: anchor_lang::system_program::ID,
    }
    .to_account_metas(None);

    SolanaInstruction {
        program_id: sdk_pubkey(resq_airspace::id()),
        accounts: sdk_account_metas(accounts),
        data,
    }
}

#[tokio::test]
async fn outside_polygon_crossing_is_accepted_characterization() {
    let program = ProgramTest::new(
        "resq_airspace",
        sdk_pubkey(resq_airspace::id()),
        processor!(process_instruction),
    );
    let (banks_client, payer, recent_blockhash) = program.start().await;

    let owner = Keypair::new();
    let drone = Keypair::new();
    let treasury = Keypair::new();
    let property_id = str_to_bytes32("phase5ea-geofence-probe");
    let (airspace, _) = airspace_pda(&property_id);

    // A valid, non-degenerate square around (0, 0), expressed in 1e-7 degrees.
    // The submitted test crossing is in New York and is far outside this square.
    let polygon: [[i64; 2]; 8] = [
        [0, 0],
        [0, 100_000],
        [100_000, 100_000],
        [100_000, 0],
        [0, 0],
        [0, 0],
        [0, 0],
        [0, 0],
    ];

    let initialize = initialize_property_ix(
        &owner.pubkey(),
        &airspace,
        &treasury.pubkey(),
        property_id,
        polygon,
    );

    let mut init_tx = SolanaTransaction::new_with_payer(
        &[
            system_instruction::transfer(&payer.pubkey(), &owner.pubkey(), 1_000_000_000),
            initialize,
        ],
        Some(&payer.pubkey()),
    );
    init_tx.sign(&[&payer, &owner], recent_blockhash);
    banks_client.process_transaction(init_tx).await.unwrap();

    let clock: Clock = banks_client.get_sysvar().await.unwrap();
    let crossed_at = clock.unix_timestamp - 30;
    let crossing = record_crossing_ix(
        &drone.pubkey(),
        &airspace,
        &treasury.pubkey(),
        crossed_at,
    );

    let mut crossing_tx = SolanaTransaction::new_with_payer(
        &[
            system_instruction::transfer(&payer.pubkey(), &drone.pubkey(), 1_000_000_000),
            crossing,
        ],
        Some(&payer.pubkey()),
    );
    let latest_blockhash = banks_client.get_latest_blockhash().await.unwrap();
    crossing_tx.sign(&[&payer, &drone], latest_blockhash);

    let result = banks_client.process_transaction(crossing_tx).await;

    // Characterization assertion: the pinned implementation currently accepts
    // a globally valid coordinate even though it is outside the stored polygon.
    // Reverse this assertion when polygon enforcement is implemented.
    assert!(
        result.is_ok(),
        "Pinned ResQ source unexpectedly rejected the outside-polygon crossing: {result:?}"
    );
}
