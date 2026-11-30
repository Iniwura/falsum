// FALSUM Phase5EA behavioral characterization probe.
 // Runs only in a disposable checkout of the pinned ResQ source.
 // It submits a delivery record outside a Permit-policy airspace and altitude band.

use anchor_lang::{AccountDeserialize, AccountSerialize, InstructionData, ToAccountMetas};
use solana_account::Account;
use solana_account_info::AccountInfo;
use solana_instruction::{AccountMeta, Instruction as SolanaInstruction};
use solana_program_entrypoint::ProgramResult;
use solana_program_test::{processor, ProgramTest};
use solana_pubkey::Pubkey as SolanaPubkey;
use solana_sdk::program_error::ProgramError;
use solana_sdk::{signature::Keypair, signer::Signer, sysvar::clock::Clock};
use solana_system_interface::instruction as system_instruction;
use solana_transaction::Transaction;

use resq_airspace::state::airspace_account::{AccessPolicy, AirspaceAccount};
use resq_delivery::state::delivery_record::DeliveryRecord;

#[allow(unsafe_code)]
fn process_instruction(
    program_id: &SolanaPubkey,
    accounts: &[AccountInfo],
    data: &[u8],
) -> ProgramResult {
    let program_id = anchor_pubkey(*program_id);
    resq_delivery::entry(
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

fn cid_to_bytes(cid: &str) -> [u8; 64] {
    let mut output = [0u8; 64];
    let bytes = cid.as_bytes();
    let len = bytes.len().min(64);
    output[..len].copy_from_slice(&bytes[..len]);
    output
}

fn delivery_pda(drone: &SolanaPubkey, delivered_at: i64) -> (SolanaPubkey, u8) {
    SolanaPubkey::find_program_address(
        &[b"delivery", drone.as_ref(), &delivered_at.to_le_bytes()],
        &sdk_pubkey(resq_delivery::id()),
    )
}

fn record_delivery_ix(
    drone: &SolanaPubkey,
    airspace: &SolanaPubkey,
    record_pda: &SolanaPubkey,
    ipfs_cid: [u8; 64],
    lat: i64,
    lon: i64,
    alt_m: u32,
    delivered_at: i64,
) -> SolanaInstruction {
    let data = resq_delivery::instruction::RecordDelivery {
        ipfs_cid,
        lat,
        lon,
        alt_m,
        delivered_at,
    }
    .data();

    let accounts = resq_delivery::accounts::RecordDelivery {
        drone: anchor_pubkey(*drone),
        airspace: anchor_pubkey(*airspace),
        delivery_record: anchor_pubkey(*record_pda),
        system_program: anchor_lang::system_program::ID,
    }
    .to_account_metas(None);

    SolanaInstruction {
        program_id: sdk_pubkey(resq_delivery::id()),
        accounts: sdk_account_metas(accounts),
        data,
    }
}

#[tokio::test]
async fn delivery_record_accepted_outside_airspace_policy_characterization() {
    let mut program = ProgramTest::new(
        "resq_delivery",
        sdk_pubkey(resq_delivery::id()),
        processor!(process_instruction),
    );

    // Valid serialized AirspaceAccount: Permit policy, altitude 100..=200 m,
    // and a square polygon around (0, 0). The delivery point is in New York.
    let owner = Keypair::new();
    let property_id = [0x42u8; 32];
    let (airspace_pubkey, bump) = SolanaPubkey::find_program_address(
        &[b"airspace".as_ref(), property_id.as_ref()],
        &sdk_pubkey(resq_airspace::id()),
    );
    let treasury = SolanaPubkey::new_unique();
    let state = AirspaceAccount {
        owner: anchor_pubkey(owner.pubkey()),
        property_id,
        min_alt_m: 100,
        max_alt_m: 200,
        poly: [
            [0, 0],
            [0, 100_000],
            [100_000, 100_000],
            [100_000, 0],
            [0, 0],
            [0, 0],
            [0, 0],
            [0, 0],
        ],
        vertex_count: 4,
        policy: AccessPolicy::Permit,
        fee_lamports: 500_000,
        treasury: anchor_pubkey(treasury),
        bump,
    };
    let mut data = Vec::with_capacity(AirspaceAccount::LEN);
    state.try_serialize(&mut data).unwrap();
    assert_eq!(data.len(), AirspaceAccount::LEN);
    program.add_account(
        airspace_pubkey,
        Account {
            lamports: 1_000_000,
            data,
            owner: sdk_pubkey(resq_airspace::id()),
            executable: false,
            rent_epoch: 0,
        },
    );

    let (banks_client, payer, recent_blockhash) = program.start().await;
    let drone = Keypair::new();
    let clock: Clock = banks_client.get_sysvar().await.unwrap();
    let delivered_at = clock.unix_timestamp - 30;
    let (record_pda, _) = delivery_pda(&drone.pubkey(), delivered_at);

    let instruction = record_delivery_ix(
        &drone.pubkey(),
        &airspace_pubkey,
        &record_pda,
        cid_to_bytes("QmResQTestCID1234567890abcdefghijklmnopqrstuvwxyz"),
        407_128_000,  // 40.7128 degrees: outside the stored polygon
        -740_060_000, // -74.0060 degrees: outside the stored polygon
        5_000,        // outside the configured 100..=200 m altitude band
        delivered_at,
    );

    let fund = system_instruction::transfer(&payer.pubkey(), &drone.pubkey(), 10_000_000);
    let mut tx = Transaction::new_with_payer(&[fund, instruction], Some(&payer.pubkey()));
    tx.sign(&[&payer, &drone], recent_blockhash);
    let result = banks_client.process_transaction(tx).await;

    // Characterization assertion: delivery recording currently succeeds without
    // a Permit account or any comparison against the referenced airspace policy.
    assert!(
        result.is_ok(),
        "Pinned ResQ source unexpectedly enforced the referenced airspace policy: {result:?}"
    );

    let account = banks_client.get_account(record_pda).await.unwrap().unwrap();
    let record: DeliveryRecord =
        DeliveryRecord::try_deserialize(&mut account.data.as_slice()).unwrap();
    assert_eq!(sdk_pubkey(record.drone_pda), drone.pubkey());
    assert_eq!(sdk_pubkey(record.airspace_pda), airspace_pubkey);
    assert_eq!(record.lat, 407_128_000);
    assert_eq!(record.lon, -740_060_000);
    assert_eq!(record.alt_m, 5_000);
}
